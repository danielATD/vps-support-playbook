"""Inside-out checks for an Ubuntu or Debian server: run on the server itself (console, SSH or the provider's agent).

Read only. Each check returns {"check", "status" (ok, warn, crit, skip), "layer", "detail", "fix"}.
The parsers are separate functions so they can be tested with real command output.
"""
import os
import re
import shutil
import subprocess
from pathlib import Path


def check(name, status, layer, detail, fix=""):
    return {"check": name, "status": status, "layer": layer, "detail": detail, "fix": fix}


def sh(cmd, timeout=10):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout + p.stderr
    except FileNotFoundError:
        return 127, f"{cmd[0]}: not found"
    except subprocess.TimeoutExpired:
        return 124, f"{' '.join(cmd)}: timed out after {timeout}s"


# ---------------------------------------------------------------- parsers
def parse_os_release(text):
    vals = dict(re.findall(r'^(\w+)="?([^"\n]*)"?$', text, re.M))
    return vals.get("PRETTY_NAME", "unknown")


def parse_ss_listen(text):
    """Ports in LISTEN from `ss -ltnH` (also accepts the header line)."""
    ports = set()
    for line in text.splitlines():
        cols = line.split()
        if len(cols) >= 4 and cols[0] == "LISTEN":
            local = cols[3]
            port = local.rsplit(":", 1)[-1]
            if port.isdigit():
                ports.add(int(port))
    return ports


DROP_RE = re.compile(r"^-A INPUT\b.*?--dport (\d+)\b.*?-j (DROP|REJECT)", re.M)
POLICY_RE = re.compile(r"^-P INPUT (\w+)", re.M)
ACCEPT_RE = re.compile(r"^-A INPUT\b.*?--dport (\d+)\b.*?-j ACCEPT", re.M)


def parse_iptables(text):
    """From `iptables -S INPUT`: the default policy, ports explicitly dropped and ports explicitly accepted."""
    pol = POLICY_RE.search(text)
    return {"policy": pol.group(1) if pol else "unknown",
            "dropped": sorted({int(p) for p, _ in DROP_RE.findall(text)}),
            "accepted": sorted({int(p) for p in ACCEPT_RE.findall(text)})}


def parse_meminfo(text):
    vals = {k: int(v) for k, v in re.findall(r"^(\w+):\s+(\d+) kB", text, re.M)}
    total = vals.get("MemTotal", 0)
    avail = vals.get("MemAvailable", vals.get("MemFree", 0))
    return {"total_mb": total // 1024, "available_mb": avail // 1024, "available_pct": round(100 * avail / total, 1) if total else 0.0}


def blocked_ports(fw, ports):
    """Which of the wanted ports the firewall rules stop."""
    out = []
    for p in ports:
        if p in fw["dropped"]:
            out.append(p)
        elif fw["policy"] in ("DROP", "REJECT") and p not in fw["accepted"]:
            out.append(p)
    return out


# ---------------------------------------------------------------- checks
def has_systemd():
    return Path("/run/systemd/system").is_dir()


def service_check(name):
    if has_systemd():
        code, out = sh(["systemctl", "is-active", name])
        state = out.strip() or "unknown"
        running = code == 0
        how = f"systemctl is-active {name}: {state}"
        fix = f"systemctl start {name}; journalctl -u {name} -n 50"
    else:
        proc = "sshd" if name in ("ssh", "sshd") else name
        code, out = sh(["pgrep", "-x", proc])
        running = code == 0
        how = f"pgrep -x {proc}: {'running, pid ' + out.split()[0] if running and out.split() else 'no process'}"
        fix = f"start {proc} and read its log"
    if running:
        return check(f"Service {name}", "ok", "service", how)
    return check(f"Service {name}", "crit", "service", how, fix)


def listen_check(ports):
    code, out = sh(["ss", "-ltnH"])
    if code != 0:
        return [check("Listening ports", "skip", "service", out.strip()[:120])]
    listening = parse_ss_listen(out)
    res = []
    for p in ports:
        if p in listening:
            res.append(check(f"Listening on {p}", "ok", "service", f"ss -ltn shows port {p} in LISTEN"))
        else:
            res.append(check(f"Listening on {p}", "crit", "service", f"nothing listens on port {p}", "start the service or check the port in its config"))
    return res


def firewall_check(ports):
    if not shutil.which("iptables"):
        return [check("Firewall", "skip", "firewall", "iptables is not installed")]
    code, out = sh(["iptables", "-S", "INPUT"])
    if code != 0:
        return [check("Firewall", "skip", "firewall", out.strip()[:160] or "iptables needs root")]
    fw = parse_iptables(out)
    blocked = blocked_ports(fw, ports)
    detail = f"INPUT policy {fw['policy']}, dropped ports {fw['dropped'] or 'none'}"
    if blocked:
        rules = [ln for ln in out.splitlines() if any(f"--dport {p} " in ln + " " for p in blocked)]
        return [check("Firewall", "crit", "firewall", f"{detail}. Blocks {', '.join(map(str, blocked))}: {'; '.join(rules) or 'default policy'}",
                      "remove the rule (iptables -D ...) or allow the port, after confirming with the customer that nobody added it on purpose")]
    return [check("Firewall", "ok", "firewall", detail)]


def dns_check(name):
    code, out = sh(["getent", "ahosts", name], timeout=12)
    resolv = Path("/etc/resolv.conf").read_text() if Path("/etc/resolv.conf").exists() else ""
    servers = re.findall(r"^nameserver\s+(\S+)", resolv, re.M)
    if code == 0 and out.strip():
        return check("DNS resolver", "ok", "system", f"{name} resolves to {out.split()[0]} (nameserver {', '.join(servers) or 'none'})")
    return check("DNS resolver", "crit", "system", f"{name} does not resolve, nameserver {', '.join(servers) or 'none'} in /etc/resolv.conf",
                 "point /etc/resolv.conf (or netplan, or systemd-resolved) to a working resolver")


def disk_check(path, warn=85, crit=95):
    try:
        st = os.statvfs(path)
    except OSError as err:
        return check(f"Disk {path}", "skip", "system", str(err))
    total = st.f_blocks * st.f_frsize
    free = st.f_bavail * st.f_frsize
    used = round(100 * (total - free) / total, 1) if total else 0.0
    status = "crit" if used >= crit else "warn" if used >= warn else "ok"
    return check(f"Disk {path}", status, "system", f"{used}% used, {free // 1048576} MB free",
                 "" if status == "ok" else f"du -xh {path} --max-depth=2 | sort -h | tail; clear logs or old files with the customer")


def memory_check(warn=15, crit=5):
    m = parse_meminfo(Path("/proc/meminfo").read_text())
    pct = m["available_pct"]
    status = "crit" if pct <= crit else "warn" if pct <= warn else "ok"
    return check("Memory", status, "system", f"{m['available_mb']} MB available of {m['total_mb']} MB ({pct}%)",
                 "" if status == "ok" else "ps aux --sort=-%mem | head")


def load_check():
    load1 = float(Path("/proc/loadavg").read_text().split()[0])
    cpus = os.cpu_count() or 1
    ratio = load1 / cpus
    status = "crit" if ratio >= 2 else "warn" if ratio >= 1 else "ok"
    return check("CPU load", status, "system", f"load {load1} on {cpus} CPUs", "" if status == "ok" else "top -o %CPU; ps aux --sort=-%cpu | head")


def run(services=("sshd",), ports=(22,), paths=("/",), dns_name="deb.debian.org"):
    osr = Path("/etc/os-release")
    res = {"host": os.uname().nodename, "os": parse_os_release(osr.read_text()) if osr.exists() else "unknown",
           "init": "systemd" if has_systemd() else "no systemd (container)", "checks": []}
    c = res["checks"]
    c += [service_check(s) for s in services]
    c += listen_check(ports)
    c += firewall_check(ports)
    c.append(dns_check(dns_name))
    c += [disk_check(p) for p in paths]
    c.append(memory_check())
    c.append(load_check())
    return res
