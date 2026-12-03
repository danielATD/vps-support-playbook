"""python -m vpscheck reach|inside|note|macro|macros  (see README)."""
import argparse
import json
import sys
from pathlib import Path

from . import inside, macros, reach, report, verdict


def ports_arg(s):
    return [int(x) for x in s.split(",") if x.strip()]


def dump(path, data):
    if path == "-":
        print(json.dumps(data, indent=2))
    elif path:
        Path(path).write_text(json.dumps(data, indent=2) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vpscheck")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("reach", help="outside-in checks against a server: DNS, ping, ports, TLS, path")
    r.add_argument("host")
    r.add_argument("--ports", type=ports_arg, default=[22, 3389])
    r.add_argument("--count", type=int, default=4, help="ping count")
    r.add_argument("--timeout", type=float, default=3.0)
    r.add_argument("--tls", type=int, help="also check the certificate on this port")
    r.add_argument("--no-trace", action="store_true")
    r.add_argument("--slow-ms", type=float, default=verdict.SLOW_MS)
    r.add_argument("--json", help="save the raw result and verdict to this file")
    i = sub.add_parser("inside", help="checks on the server itself (Ubuntu or Debian)")
    i.add_argument("--service", action="append", help="service to check, can repeat (default sshd)")
    i.add_argument("--port", action="append", type=int, help="port that must be listening and allowed, can repeat (default 22)")
    i.add_argument("--path", action="append", help="filesystem to check, can repeat (default /)")
    i.add_argument("--dns-name", default="deb.debian.org")
    i.add_argument("--json")
    n = sub.add_parser("note", help="escalation note for Tier 2 from saved JSON results")
    n.add_argument("--ticket", required=True)
    n.add_argument("--says", required=True, help="what the customer wrote")
    n.add_argument("--reach")
    n.add_argument("--inside")
    n.add_argument("--done", action="append", help="a step already done, can repeat")
    m = sub.add_parser("macro", help="print one ticket macro")
    m.add_argument("id", nargs="?")
    ms = sub.add_parser("macros", help="write or check the macros/ folder")
    ms.add_argument("--write")
    ms.add_argument("--check")
    a = ap.parse_args(argv)

    if a.cmd == "reach":
        res = reach.run(a.host, a.ports, a.count, a.timeout, not a.no_trace, a.tls)
        found = verdict.reach_verdict(res, a.slow_ms)
        sys.stdout.write(report.reach_text(res, found))
        dump(a.json, {"result": res, "verdict": found})
        return verdict.exit_code(found)
    if a.cmd == "inside":
        res = inside.run(a.service or ["sshd"], a.port or [22], a.path or ["/"], a.dns_name)
        found = verdict.inside_verdict(res)
        sys.stdout.write(report.inside_text(res, found))
        dump(a.json, {"result": res, "verdict": found})
        return verdict.exit_code(found)
    if a.cmd == "note":
        rj = json.loads(Path(a.reach).read_text()) if a.reach else {}
        ij = json.loads(Path(a.inside).read_text()) if a.inside else {}
        sys.stdout.write(report.note(a.ticket, a.says, rj.get("result"), rj.get("verdict"), ij.get("result"), ij.get("verdict"), a.done))
        return 0
    if a.cmd == "macro":
        if not a.id:
            for x in macros.MACROS:
                print(f"{x['id']:<24} {x['title']}")
            return 0
        try:
            sys.stdout.write(macros.markdown(macros.get(a.id)))
        except KeyError:
            print(f"unknown macro {a.id}", file=sys.stderr)
            return 2
        return 0
    files = {f"{x['id']}.md": macros.markdown(x) for x in macros.MACROS}
    files["README.md"] = macros.index_markdown()
    if a.write:
        d = Path(a.write)
        d.mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            (d / name).write_text(text)
        print(f"wrote {len(files)} files to {d}")
        return 0
    if a.check:
        d = Path(a.check)
        stale = [n for n, t in files.items() if not (d / n).exists() or (d / n).read_text() != t]
        if stale:
            print("out of date: " + ", ".join(stale), file=sys.stderr)
            return 1
        print(f"{len(files)} macro files match vpscheck/macros.py")
        return 0
    ap.error("macros needs --write or --check")
    return 2


if __name__ == "__main__":
    sys.exit(main())
