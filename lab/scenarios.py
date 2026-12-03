"""Runs the support lab: for each ticket, break a lab VPS for real, diagnose it from outside and inside, write the
escalation note, fix it and check again. Needs Docker and the containers from lab/docker-compose.yml.

    python lab/scenarios.py run/lab            (writes one folder per ticket and summary.md)
    python lab/scenarios.py --list
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HOSTS = {"vps-ubuntu": "172.30.0.11", "vps-debian": "172.30.0.12"}
INSIDE_ARGS = ["--service", "sshd", "--service", "nginx", "--port", "22", "--port", "80", "--path", "/", "--path", "/data", "--dns-name", "deb.debian.org"]

SCENARIOS = [
    dict(id="T-1001", host="vps-ubuntu", macro="ssh-cannot-connect", says="SSH says connection refused since this morning.",
         fault="sshd stopped", brk=[["pkill", "-x", "sshd"]], fix=[["/usr/sbin/sshd"]],
         reach_ports="22,80", expect_reach="service", expect_inside="service"),
    dict(id="T-1002", host="vps-debian", macro="ssh-cannot-connect", says="My SSH client just hangs and then times out. The website still works.",
         fault="iptables rule drops port 22", brk=[["iptables", "-I", "INPUT", "-p", "tcp", "--dport", "22", "-j", "DROP"]],
         fix=[["iptables", "-D", "INPUT", "-p", "tcp", "--dport", "22", "-j", "DROP"]],
         reach_ports="22,80", expect_reach="firewall", expect_inside="firewall"),
    dict(id="T-1003", host="vps-ubuntu", macro="platform-slow", says="My server cannot download updates and my app says it cannot find the data feed by name. I can log in fine.",
         fault="resolver in /etc/resolv.conf points to an address that does not answer",
         brk=[["sh", "-c", "cp /etc/resolv.conf /tmp/resolv.conf.bak && echo 'nameserver 192.0.2.53' > /etc/resolv.conf"]],
         fix=[["sh", "-c", "cat /tmp/resolv.conf.bak > /etc/resolv.conf"]],
         reach_ports="22,80", expect_reach="client", expect_inside="system"),
    dict(id="T-1004", host="vps-debian", macro="disk-full", says="My programs crash and the log says no space left on device.",
         fault="/data filled to 100%", brk=[["sh", "-c", "dd if=/dev/zero of=/data/fill bs=1M count=40 2>&1 | tail -1; true"]],
         fix=[["rm", "-f", "/data/fill"]],
         reach_ports="22,80", expect_reach="client", expect_inside="system"),
    dict(id="T-1005", host="vps-ubuntu", macro="platform-slow", says="Everything on the server feels slow from my office, every click takes a moment.",
         fault="200 ms of delay added on the network interface with tc netem",
         brk=[["tc", "qdisc", "add", "dev", "eth0", "root", "netem", "delay", "200ms"]], fix=[["tc", "qdisc", "del", "dev", "eth0", "root"]],
         reach_ports="22,80", expect_reach="network", expect_inside="none"),
    dict(id="T-1006", host="vps-debian", macro="server-down", says="My VPS is down, nothing connects.",
         fault="VPS cut off the network (docker network disconnect)", host_brk=[["docker", "network", "disconnect", "vps-lab", "vps-debian"]],
         host_fix=[["docker", "network", "connect", "--ip", HOSTS["vps-debian"], "vps-lab", "vps-debian"]],
         reach_ports="22,80", expect_reach="network", expect_inside=None),
    dict(id="T-1007", host=None, target="vps-7731.lab-broker-vps.invalid", macro="domain-not-resolving",
         says="I cannot connect to vps-7731.lab-broker-vps.invalid any more.", fault="none on the server: the name has no DNS record",
         reach_ports="22,3389", expect_reach="dns", expect_inside=None),
]


def sh(cmd, timeout=120):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def dexec(host, cmd):
    return sh(["docker", "exec", "-w", "/opt/playbook", "-e", "PYTHONDONTWRITEBYTECODE=1", host] + cmd)


def reach(target, ports, out, name, extra=()):
    code, text = sh([sys.executable, "-m", "vpscheck", "reach", target, "--ports", ports, "--count", "5", "--timeout", "3", *extra,
                     "--json", str(out / f"{name}.json")])
    (out / f"{name}.txt").write_text(text)
    return json.loads((out / f"{name}.json").read_text())


def inside(host, out, name):
    code, text = dexec(host, ["python3", "-m", "vpscheck", "inside", *INSIDE_ARGS, "--json", "/tmp/inside.json"])
    (out / f"{name}.txt").write_text(text)
    _, js = sh(["docker", "exec", host, "cat", "/tmp/inside.json"])
    (out / f"{name}.json").write_text(js)
    return json.loads(js)


def run_scenario(s, base):
    out = base / s["id"]
    out.mkdir(parents=True, exist_ok=True)
    target = s.get("target") or HOSTS[s["host"]]
    log = [f"# {s['id']}  fault: {s['fault']}"]
    for cmd in s.get("brk", []):
        code, text = dexec(s["host"], cmd)
        log.append(f"$ docker exec {s['host']} {' '.join(cmd)}  (exit {code})\n{text}".rstrip())
    for cmd in s.get("host_brk", []):
        code, text = sh(cmd)
        log.append(f"$ {' '.join(cmd)}  (exit {code})\n{text}".rstrip())
    time.sleep(2)
    r = reach(target, s["reach_ports"], out, "reach")
    got_reach = r["verdict"][0]["layer"]
    got_inside = None
    if s["host"]:
        i = inside(s["host"], out, "inside")
        got_inside = i["verdict"][0]["layer"]
    args = [sys.executable, "-m", "vpscheck", "note", "--ticket", s["id"], "--says", s["says"], "--reach", str(out / "reach.json")]
    if s["host"]:
        args += ["--inside", str(out / "inside.json")]
    (out / "escalation-note.md").write_text(sh(args)[1])
    for cmd in s.get("fix", []):
        code, text = dexec(s["host"], cmd)
        log.append(f"$ docker exec {s['host']} {' '.join(cmd)}  (exit {code})\n{text}".rstrip())
    for cmd in s.get("host_fix", []):
        code, text = sh(cmd)
        log.append(f"$ {' '.join(cmd)}  (exit {code})\n{text}".rstrip())
    (out / "fault-and-fix.txt").write_text("\n".join(log) + "\n")
    after = None
    if s["host"]:
        time.sleep(2)
        after = reach(target, s["reach_ports"], out, "reach-after-fix")["verdict"][0]["layer"]
    ok = got_reach == s["expect_reach"] and (s["expect_inside"] is None or got_inside == s["expect_inside"])
    return dict(id=s["id"], host=s["host"] or "none", fault=s["fault"], expect_reach=s["expect_reach"], got_reach=got_reach,
                expect_inside=s["expect_inside"], got_inside=got_inside, after=after, ok=ok, macro=s["macro"])


def summary(rows, healthy):
    out = ["# Lab run", "", "Each ticket: fault caused on a lab VPS, the verdict from outside (reach) and from inside, and the verdict after the fix.", "",
           "Healthy baseline before any fault: " + ", ".join(f"{h} {v}" for h, v in healthy.items()), "",
           "| Ticket | Host | Fault caused | Expected | Outside verdict | Inside verdict | After fix | Match |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        exp = r["expect_reach"] + (f", inside {r['expect_inside']}" if r["expect_inside"] else "")
        out.append(f"| {r['id']} | {r['host']} | {r['fault']} | {exp} | {r['got_reach']} | {r['got_inside'] or 'not run'} | {r['after'] or 'not run'} | {'yes' if r['ok'] else 'NO'} |")
    out.append("")
    out.append(f"{sum(r['ok'] for r in rows)} of {len(rows)} tickets got the expected verdict.")
    return "\n".join(out) + "\n"


def main(argv):
    if "--list" in argv:
        for s in SCENARIOS:
            print(s["id"], s["host"], s["fault"])
        return 0
    base = Path(argv[1] if len(argv) > 1 else "run/lab")
    base.mkdir(parents=True, exist_ok=True)
    healthy = {}
    hb = base / "healthy"
    hb.mkdir(exist_ok=True)
    for h, ip in HOSTS.items():
        healthy[h] = reach(ip, "22,80", hb, f"reach-{h}")["verdict"][0]["layer"]
        inside(h, hb, f"inside-{h}")
    reach(HOSTS["vps-ubuntu"], "443", hb, "reach-tls-vps-ubuntu", ["--tls", "443", "--no-trace"])  # the lab certificate is self-signed
    rows = [run_scenario(s, base) for s in SCENARIOS]
    text = summary(rows, healthy)
    (base / "summary.md").write_text(text)
    print(text)
    return 0 if all(r["ok"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
