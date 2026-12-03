import unittest

from vpscheck.verdict import exit_code, inside_verdict, reach_verdict


def res(ports, ping=(4, 4, 0.5), dns_ok=True, tls=None):
    sent, got, avg = ping
    return {"host": "203.0.113.10", "ip": "203.0.113.10", "checked_at": "now",
            "dns": {"ok": dns_ok, "addresses": ["203.0.113.10"] if dns_ok else [], "literal": True, "ms": 0, "error": None if dns_ok else "Name or service not known"},
            "ping": {"sent": sent, "received": got, "avg_ms": avg if got else None, "max_ms": avg if got else None},
            "ports": [{"port": p, "state": s, "ms": ms} for p, s, ms in ports], "tls": tls, "trace": None}


class ReachVerdict(unittest.TestCase):
    def test_dns_failure_stops_everything(self):
        f = reach_verdict(res([], dns_ok=False))
        self.assertEqual([x["layer"] for x in f], ["dns"])
        self.assertIn("IP address", f[0]["customer"])

    def test_refused_port_is_the_service(self):
        f = reach_verdict(res([(22, "refused", 0.4), (80, "open", 0.5)]))
        self.assertEqual(f[0]["layer"], "service")
        self.assertIn("22 (SSH)", f[0]["summary"])

    def test_timeout_with_another_port_open_is_the_firewall(self):
        f = reach_verdict(res([(22, "timeout", 3000), (80, "open", 0.5)]))
        self.assertEqual(f[0]["layer"], "firewall")
        self.assertIn("80 (HTTP) open", f[0]["summary"])

    def test_timeout_with_only_ping_is_the_firewall(self):
        f = reach_verdict(res([(3389, "timeout", 3000)]))
        self.assertEqual(f[0]["layer"], "firewall")
        self.assertIn("ping replies", f[0]["summary"])

    def test_nothing_answers_is_the_network(self):
        f = reach_verdict(res([(22, "timeout", 3000), (80, "unreachable", 3000)], ping=(4, 0, None)))
        self.assertEqual(len(f), 1)
        self.assertEqual(f[0]["layer"], "network")
        self.assertIn("power state", f[0]["next"])

    def test_refused_without_ping_still_means_the_host_is_up(self):
        f = reach_verdict(res([(22, "refused", 1.0)], ping=(4, 0, None)))
        self.assertEqual(f[0]["layer"], "service")

    def test_slow_answers_are_the_network(self):
        f = reach_verdict(res([(22, "open", 201.0), (80, "open", 200.4)], ping=(5, 5, 200.3)))
        self.assertEqual(f[0]["layer"], "network")
        self.assertIn("201.0 ms", f[0]["summary"])

    def test_slow_limit_can_change(self):
        f = reach_verdict(res([(22, "open", 90.0)], ping=(5, 5, 85.0)), slow_ms=80)
        self.assertEqual(f[0]["layer"], "network")

    def test_bad_certificate_is_reported(self):
        f = reach_verdict(res([(443, "open", 1.0)], tls={"ok": False, "port": 443, "error": "certificate is self-signed, browsers will warn"}))
        self.assertEqual(f[0]["layer"], "service")
        self.assertIn("self-signed", f[0]["summary"])

    def test_everything_fine_points_to_the_client(self):
        f = reach_verdict(res([(22, "open", 0.5), (3389, "open", 0.6)]))
        self.assertEqual(f[0]["layer"], "client")
        self.assertIn("hotspot", f[0]["customer"])
        self.assertEqual(exit_code(f), 0)

    def test_two_problems_are_both_listed(self):
        f = reach_verdict(res([(22, "refused", 0.5), (3389, "timeout", 3000), (80, "open", 0.5)]))
        self.assertEqual([x["layer"] for x in f], ["service", "firewall"])
        self.assertEqual(exit_code(f), 2)

    def test_customer_replies_have_no_jargon(self):
        for case in (res([(22, "refused", 1)]), res([(22, "timeout", 3000), (80, "open", 1)]), res([(22, "timeout", 3000)], ping=(4, 0, None))):
            reply = reach_verdict(case)[0]["customer"]
            for word in ("iptables", "TCP", "RST", "SYN", "sshd", "TermService"):
                self.assertNotIn(word, reply)


def chk(name, status, layer):
    return {"check": name, "status": status, "layer": layer, "detail": "d", "fix": "f"}


class InsideVerdict(unittest.TestCase):
    def test_all_ok(self):
        f = inside_verdict({"checks": [chk("Disk /", "ok", "system")]})
        self.assertEqual(f[0]["layer"], "none")
        self.assertEqual(exit_code(f), 0)

    def test_critical_before_warning(self):
        f = inside_verdict({"checks": [chk("Memory", "warn", "system"), chk("Firewall", "crit", "firewall")]})
        self.assertEqual([x["layer"] for x in f], ["firewall", "system"])

    def test_layer_order_among_criticals(self):
        f = inside_verdict({"checks": [chk("Disk /data", "crit", "system"), chk("Service sshd", "crit", "service")]})
        self.assertEqual(f[0]["layer"], "service")

    def test_skipped_checks_do_not_count(self):
        f = inside_verdict({"checks": [chk("Firewall", "skip", "firewall")]})
        self.assertEqual(f[0]["layer"], "none")


if __name__ == "__main__":
    unittest.main()
