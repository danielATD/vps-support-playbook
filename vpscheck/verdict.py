"""Turns check results into one verdict: which layer is at fault, what to do next and what to tell the customer.

Layers, from the customer outwards:
  dns       the name does not point to the server
  network   nothing answers at all, or the path is slow
  firewall  the server is up but a port is silently dropped
  service   the server answers but nothing listens on the port
  system    inside the server: disk, memory, CPU, resolver
  client    everything answers from here, so look at the customer's side
"""
from .reach import PORT_NAMES

SLOW_MS = 150.0
LAYER_ORDER = ["dns", "network", "firewall", "service", "system", "client", "none"]


def v(layer, summary, next_step, customer, evidence):
    return {"layer": layer, "summary": summary, "next": next_step, "customer": customer, "evidence": evidence}


def pname(port):
    n = PORT_NAMES.get(port)
    return f"{port} ({n})" if n else str(port)


def reach_verdict(r, slow_ms=SLOW_MS):
    """Verdict from the outside-in checks. Returns a list of findings, the most important first."""
    if not r["dns"]["ok"]:
        return [v("dns", f"{r['host']} does not resolve: {r['dns']['error']}.",
                  "Check the record at the DNS provider (A record, typo, expired domain). Try the server IP directly.",
                  "The name you are using does not point to any server right now, so the connection never starts. Can you try with the IP address from your welcome email?",
                  [f"DNS lookup failed: {r['dns']['error']}"])]
    ports = r["ports"]
    opened = [p for p in ports if p["state"] == "open"]
    refused = [p for p in ports if p["state"] == "refused"]
    dropped = [p for p in ports if p["state"] in ("timeout", "unreachable")]
    pg = r.get("ping") or {}
    ping_ok = pg.get("received", 0) > 0
    found = []
    if not opened and not refused and not ping_ok:
        found.append(v("network", f"Nothing answers on {r['ip']}: no ping replies and every port times out.",
                       "Check the power state and the console in the panel. If the VPS is running and its console works, escalate to the network team with this note.",
                       "Your server is not answering from our side either, so this is not your computer or your internet. I am checking the server and the network path now.",
                       [f"ping {pg.get('received', 0)}/{pg.get('sent', 0)}"] + [f"TCP {pname(p['port'])} {p['state']}" for p in ports]))
        return found
    for p in refused:
        found.append(v("service", f"The server answers, but nothing is listening on port {pname(p['port'])}.",
                       "Open the console and check the service (sshd, TermService) and the port it listens on. Start it and read its log.",
                       "Your server is online, but the remote access service on it is not running, so it refuses the connection. I can check it from the console; nothing is lost on the server.",
                       [f"TCP {pname(p['port'])} refused in {p['ms']} ms (a reset came back, so the host is up)"]))
    for p in dropped:
        others = [pname(o["port"]) for o in opened]
        why = f"port {', '.join(others)} open" if others else "ping replies"
        found.append(v("firewall", f"The server is up ({why}) but port {pname(p['port'])} gets no answer at all: something drops it.",
                       "Check the server firewall (iptables, ufw, Windows Firewall) and any rule in the panel. Ask the customer if they changed firewall settings or installed security software.",
                       "Your server is online, but a firewall rule is blocking the remote access port. Did you change any firewall or security settings recently? I am checking the rules now.",
                       [f"TCP {pname(p['port'])} {p['state']} after {p['ms']} ms", f"reachable: {why}"]))
    lat = [x for x in [pg.get("avg_ms")] + [p["ms"] for p in opened] if x is not None]
    if opened and lat and max(lat) >= slow_ms:
        worst = max(lat)
        found.append(v("network", f"The server answers, but slowly: {worst} ms (limit {slow_ms:.0f} ms).",
                       "Compare with the usual latency for that location, run the trace again and check for loss. If the path is slow, escalate to the network team with the trace.",
                       "Your server is reachable, but the connection is slower than it should be. I am measuring the route now and will tell you what I find.",
                       [f"ping avg {pg.get('avg_ms')} ms, max {pg.get('max_ms')} ms"] + [f"TCP {pname(p['port'])} connect {p['ms']} ms" for p in opened]))
    tls = r.get("tls")
    if tls and not tls["ok"]:
        found.append(v("service", f"TLS on port {tls['port']}: {tls['error']}.",
                       "Check the certificate on the server (renewal, name, chain).",
                       "The secure certificate on your site has a problem, so browsers show a warning. I am checking it.",
                       [f"TLS {tls['port']}: {tls['error']}"]))
    if not found:
        found.append(v("client", "Everything answers from here, in normal time.",
                       "Ask the customer for the exact error, a screenshot, the address and port they use, and whether another network (phone hotspot) works.",
                       "From our side your server is online and answering normally. Could you send me a screenshot of the error and the address you are connecting to? Also try once from your phone's hotspot, it tells us if the problem is on your local network.",
                       [f"TCP {pname(p['port'])} open in {p['ms']} ms" for p in opened]))
    return found


def inside_verdict(res):
    """Verdict from the checks run on the server. Critical before warning, then by layer order."""
    bad = [c for c in res["checks"] if c["status"] in ("crit", "warn")]
    if not bad:
        return [v("none", "All checks inside the server pass.", "Look outside the server: network path, panel firewall, the customer's side.", "", [])]
    bad.sort(key=lambda c: (c["status"] != "crit", LAYER_ORDER.index(c["layer"])))
    return [v(c["layer"], f"{c['check']}: {c['detail']}.", c["fix"] or "watch it", "", [f"{c['check']} {c['status'].upper()}: {c['detail']}"]) for c in bad]


def exit_code(findings):
    top = findings[0]["layer"] if findings else "none"
    return 0 if top in ("none", "client") else 2
