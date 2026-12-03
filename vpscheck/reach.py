"""Outside-in checks: what a support technician can test from outside the customer's server.

Every function returns plain dicts so the result can be printed, saved as JSON and turned into an escalation note.
Only the Python standard library and the usual system tools (ping, traceroute or tracepath) are used.
"""
import ipaddress
import re
import shutil
import socket
import ssl
import subprocess
import time
from datetime import datetime, timezone

PORT_NAMES = {22: "SSH", 80: "HTTP", 443: "HTTPS", 3389: "RDP", 5985: "WinRM", 8080: "HTTP alt"}


def resolve(host):
    """DNS lookup. A literal IP address counts as resolved."""
    try:
        ipaddress.ip_address(host)
        return {"ok": True, "addresses": [host], "literal": True, "ms": 0.0, "error": None}
    except ValueError:
        pass
    t = time.perf_counter()
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror as err:
        return {"ok": False, "addresses": [], "literal": False, "ms": _ms(t), "error": str(err)}
    addrs = []
    for info in infos:
        ip = info[4][0]
        if ip not in addrs:
            addrs.append(ip)
    return {"ok": True, "addresses": addrs, "literal": False, "ms": _ms(t), "error": None}


def tcp_check(ip, port, timeout=3.0):
    """Try a TCP connection. open, refused (something answered with a reset), timeout (dropped) or unreachable."""
    t = time.perf_counter()
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return {"port": port, "state": "open", "ms": _ms(t), "error": None}
    except ConnectionRefusedError as err:
        return {"port": port, "state": "refused", "ms": _ms(t), "error": str(err)}
    except TimeoutError as err:
        return {"port": port, "state": "timeout", "ms": _ms(t), "error": str(err) or "timed out"}
    except OSError as err:
        return {"port": port, "state": "unreachable", "ms": _ms(t), "error": str(err)}


PING_RE = re.compile(r"(\d+) packets transmitted, (\d+) (?:packets )?received")
RTT_RE = re.compile(r"= [\d.]+/([\d.]+)/([\d.]+)/")


def parse_ping(text):
    m = PING_RE.search(text)
    sent, got = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
    r = RTT_RE.search(text)
    return {"sent": sent, "received": got, "avg_ms": float(r.group(1)) if r else None, "max_ms": float(r.group(2)) if r else None}


def ping(ip, count=4):
    if not shutil.which("ping"):
        return {"sent": 0, "received": 0, "avg_ms": None, "max_ms": None, "skipped": "ping is not installed"}
    try:
        p = subprocess.run(["ping", "-n", "-c", str(count), "-W", "1", ip], capture_output=True, text=True, timeout=count * 2 + 5)
    except subprocess.TimeoutExpired:
        return {"sent": count, "received": 0, "avg_ms": None, "max_ms": None}
    return parse_ping(p.stdout)


def trace(ip, max_hops=12):
    """Hop list with traceroute, or tracepath if traceroute is missing. Only for the note, never for the verdict."""
    if shutil.which("traceroute"):
        cmd = ["traceroute", "-n", "-q", "1", "-w", "1", "-m", str(max_hops), ip]
    elif shutil.which("tracepath"):
        cmd = ["tracepath", "-n", "-m", str(max_hops), ip]
    else:
        return {"tool": None, "lines": [], "skipped": "traceroute and tracepath are not installed"}
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=max_hops * 3 + 5)
        out = p.stdout
    except subprocess.TimeoutExpired as err:
        out = (err.stdout or b"").decode() if isinstance(err.stdout, bytes) else (err.stdout or "")
    lines = [ln.rstrip() for ln in out.splitlines() if ln.strip()]
    return {"tool": cmd[0], "lines": lines[:max_hops + 2]}


def tls_check(host, ip, port=443, timeout=4.0):
    """Verified TLS handshake. On success: issuer and days left. On failure: the reason the customer's browser would give."""
    ctx = ssl.create_default_context()
    server_name = None if _is_ip(host) else host
    try:
        with socket.create_connection((ip, port), timeout=timeout) as raw:
            with ctx.wrap_socket(raw, server_hostname=server_name or ip) as tls:
                cert = tls.getpeercert()
    except ssl.SSLCertVerificationError as err:
        return {"ok": False, "port": port, "error": _tls_reason(err)}
    except (OSError, ssl.SSLError) as err:
        return {"ok": False, "port": port, "error": f"no TLS handshake: {err}"}
    expires = datetime.fromtimestamp(ssl.cert_time_to_seconds(cert["notAfter"]), tz=timezone.utc)
    issuer = dict(x[0] for x in cert.get("issuer", ())).get("organizationName", "unknown")
    days = (expires - datetime.now(timezone.utc)).days
    return {"ok": True, "port": port, "issuer": issuer, "expires": expires.date().isoformat(), "days_left": days, "error": None}


def _tls_reason(err):
    msg = getattr(err, "verify_message", "") or str(err)
    if "self-signed" in msg or "self signed" in msg:
        return "certificate is self-signed, browsers will warn"
    if "expired" in msg:
        return "certificate has expired"
    if "mismatch" in msg or "doesn't match" in msg:
        return "certificate is for another name"
    return f"certificate not trusted: {msg}"


def run(host, ports, count=4, timeout=3.0, do_trace=True, tls_port=None):
    """All outside-in checks against one host. Stops early only when the name does not resolve."""
    out = {"host": host, "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "dns": resolve(host)}
    if not out["dns"]["ok"]:
        out.update(ip=None, ping=None, ports=[], trace=None, tls=None)
        return out
    ip = out["dns"]["addresses"][0]
    out["ip"] = ip
    out["ping"] = ping(ip, count)
    out["ports"] = [tcp_check(ip, p, timeout) for p in ports]
    out["tls"] = tls_check(host, ip, tls_port) if tls_port else None
    out["trace"] = trace(ip) if do_trace else None
    return out


def _is_ip(s):
    try:
        ipaddress.ip_address(s)
        return True
    except ValueError:
        return False


def _ms(t):
    return round((time.perf_counter() - t) * 1000, 1)
