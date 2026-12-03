import io
import json
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from vpscheck import macros
from vpscheck.__main__ import main
from vpscheck.report import note

ROOT = Path(__file__).resolve().parent.parent
BANNED = re.compile(r"[—–·•]")


class Macros(unittest.TestCase):
    def test_ten_unique_macros_with_every_field(self):
        self.assertEqual(len(macros.MACROS), 10)
        self.assertEqual(len({m["id"] for m in macros.MACROS}), 10)
        for m in macros.MACROS:
            for _, key in macros.FIELDS:
                self.assertTrue(m[key], f"{m['id']} has no {key}")

    def test_replies_greet_and_never_ask_for_a_password(self):
        for m in macros.MACROS:
            self.assertTrue(m["reply"].startswith("Hi {name}"), m["id"])
            self.assertNotRegex(m["reply"].lower(), r"send (me|us) your password")

    def test_no_typographic_separators(self):
        for m in macros.MACROS:
            self.assertIsNone(BANNED.search(macros.markdown(m)), m["id"])

    def test_generated_folder_matches(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(["macros", "--check", str(ROOT / "macros")]), 0)

    def test_unknown_macro(self):
        self.assertEqual(main(["macro", "nope"]), 2)


class Trace(unittest.TestCase):
    def test_silent_hops_are_squeezed(self):
        from vpscheck.report import squeeze_stars
        self.assertEqual(squeeze_stars([" 1  10.0.0.1  0.4 ms", " 2  *", " 3  *", " 4  *"]), ["1  10.0.0.1  0.4 ms", "2 to 4  * no reply"])
        self.assertEqual(squeeze_stars([" 1  *", " 2  10.0.0.9  3 ms"]), ["1  *", "2  10.0.0.9  3 ms"])


class Note(unittest.TestCase):
    def test_note_from_saved_results(self):
        reach = {"host": "203.0.113.10", "ip": "203.0.113.10", "checked_at": "2026-12-03 15:00 UTC"}
        rv = [{"layer": "firewall", "summary": "port 22 dropped", "next": "check the rules", "customer": "", "evidence": ["TCP 22 timeout", "reachable: port 80 open"]}]
        ins = {"host": "vps-debian", "os": "Debian 12", "checks": [{"check": "Firewall", "status": "crit", "detail": "Blocks 22", "layer": "firewall", "fix": ""},
                                                                    {"check": "Disk /", "status": "ok", "detail": "10%", "layer": "system", "fix": ""}]}
        iv = [{"layer": "firewall", "summary": "Firewall: Blocks 22.", "next": "remove the rule", "customer": "", "evidence": []}]
        text = note("T-1", "SSH hangs", reach, rv, ins, iv, ["asked the customer for the IP"])
        self.assertIn("## Escalation T-1", text)
        self.assertIn("**Suspected layer:** firewall", text)
        self.assertIn("- TCP 22 timeout", text)
        self.assertIn("- Firewall: CRIT, Blocks 22", text)
        self.assertNotIn("Disk /", text)
        self.assertIn("asked the customer for the IP", text)

    def test_cli_note(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "r.json"
            p.write_text(json.dumps({"result": {"host": "x.invalid", "ip": None, "checked_at": "now"},
                                     "verdict": [{"layer": "dns", "summary": "x.invalid does not resolve", "next": "check the record", "customer": "", "evidence": ["DNS lookup failed"]}]}))
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(main(["note", "--ticket", "T-9", "--says", "down", "--reach", str(p)]), 0)
            self.assertIn("**Suspected layer:** dns", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
