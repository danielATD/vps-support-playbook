"""Plain text output for the terminal, and the escalation note for Tier 2 in Markdown."""
from .verdict import pname


def reach_text(r, findings):
    out = [f"vpscheck reach {r['host']}   {r['checked_at']}", ""]
    d = r["dns"]
    if d["ok"]:
        out.append(f"  DNS             ok        {', '.join(d['addresses'])}" + (" (IP given)" if d["literal"] else f" in {d['ms']} ms"))
    else:
        out.append(f"  DNS             FAILED    {d['error']}")
    pg = r.get("ping")
    if pg is not None:
        if pg.get("skipped"):
            out.append(f"  Ping            skipped   {pg['skipped']}")
        else:
            state = "ok" if pg["received"] else "NO REPLY"
            avg = f", avg {pg['avg_ms']} ms, max {pg['max_ms']} ms" if pg["avg_ms"] is not None else ""
            out.append(f"  Ping            {state:<9} {pg['received']}/{pg['sent']} replies{avg}")
    for p in r.get("ports", []):
        state = p["state"] if p["state"] == "open" else p["state"].upper()
        out.append(f"  TCP {pname(p['port']):<11} {state:<9} {p['ms']} ms")
    t = r.get("tls")
    if t:
        out.append(f"  TLS {t['port']:<11} " + (f"ok        {t['issuer']}, expires {t['expires']} ({t['days_left']} days)" if t["ok"] else f"PROBLEM   {t['error']}"))
    tr = r.get("trace")
    if tr and tr.get("lines"):
        out.append(f"  Path            {tr['tool']}:")
        out += [f"                  {ln}" for ln in squeeze_stars(tr["lines"][1:])]
    out.append("")
    out += verdict_text(findings)
    return "\n".join(out) + "\n"


def squeeze_stars(lines):
    """Hops with no reply at all become one line, so a dead path does not fill the screen."""
    out, run = [], []
    for ln in lines:
        parts = ln.split()
        if len(parts) == 2 and parts[1] == "*":
            run.append(parts[0])
            continue
        if run:
            out.append(f"{run[0]} to {run[-1]}  * no reply" if len(run) > 1 else f"{run[0]}  *")
            run = []
        out.append(ln.strip())
    if run:
        out.append(f"{run[0]} to {run[-1]}  * no reply" if len(run) > 1 else f"{run[0]}  *")
    return out


def inside_text(res, findings):
    out = [f"vpscheck inside   host {res['host']}, {res['os']}, {res['init']}", ""]
    for c in res["checks"]:
        st = c["status"] if c["status"] in ("ok", "skip") else c["status"].upper()
        out.append(f"  {c['check']:<20} {st:<5} {c['detail']}")
    out.append("")
    out += verdict_text(findings)
    return "\n".join(out) + "\n"


def verdict_text(findings):
    out = []
    for i, f in enumerate(findings):
        tag = "Verdict" if i == 0 else "Also"
        out.append(f"{tag + ':':<9} {f['layer'].upper()}. {f['summary']}")
        out.append(f"{'Next:':<9} {f['next']}")
        if f["customer"] and i == 0:
            out.append(f"{'Reply:':<9} {f['customer']}")
    return out


def note(ticket, customer_says, reach=None, reach_findings=None, inside=None, inside_findings=None, steps=None):
    """Escalation note for Tier 2: everything they need so they do not have to ask the customer again."""
    top = (inside_findings or reach_findings or [{}])[0]
    if reach_findings and reach_findings[0]["layer"] not in ("client",):
        top = reach_findings[0]
    lines = [f"## Escalation {ticket}", "",
             f"**Customer says:** {customer_says}", "",
             f"**Suspected layer:** {top.get('layer', 'unknown')}. {top.get('summary', '')}", ""]
    if reach:
        ip = f" ({reach['ip']})" if reach.get("ip") and reach["ip"] != reach["host"] else ""
        lines += [f"**Outside-in, from support ({reach['checked_at']}), target {reach['host']}{ip}:**", ""]
        lines += [f"- {e}" for f in reach_findings for e in f["evidence"]]
        lines.append("")
    if inside:
        lines += [f"**Inside the server ({inside['host']}, {inside['os']}):**", ""]
        lines += [f"- {c['check']}: {c['status'].upper()}, {c['detail']}" for c in inside["checks"] if c["status"] != "ok"] or ["- every check passed"]
        lines.append("")
    if steps:
        lines += ["**Already done at Tier 1:**", ""] + [f"- {s}" for s in steps] + [""]
    lines += [f"**Next step:** {top.get('next', '')}", ""]
    return "\n".join(lines)
