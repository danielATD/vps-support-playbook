import unittest

from vpscheck import inside

SS = """State  Recv-Q Send-Q Local Address:Port Peer Address:Port Process
LISTEN 0      511          0.0.0.0:80        0.0.0.0:*
LISTEN 0      128          0.0.0.0:22        0.0.0.0:*
LISTEN 0      128             [::]:22           [::]:*
LISTEN 0      4096   127.0.0.11:41231        0.0.0.0:*
"""

IPT_DROP = """-P INPUT ACCEPT
-A INPUT -p tcp -m tcp --dport 22 -j DROP
"""

IPT_POLICY = """-P INPUT DROP
-A INPUT -i lo -j ACCEPT
-A INPUT -p tcp -m tcp --dport 80 -j ACCEPT
-A INPUT -p tcp -m tcp --dport 443 -j ACCEPT
-A INPUT -p tcp -m tcp --dport 3306 -j REJECT --reject-with icmp-port-unreachable
"""

MEM = """MemTotal:        2000000 kB
MemFree:          100000 kB
MemAvailable:     300000 kB
"""


class Parsers(unittest.TestCase):
    def test_ss(self):
        self.assertEqual(inside.parse_ss_listen(SS), {22, 80, 41231})

    def test_iptables_drop_rule(self):
        fw = inside.parse_iptables(IPT_DROP)
        self.assertEqual(fw, {"policy": "ACCEPT", "dropped": [22], "accepted": []})
        self.assertEqual(inside.blocked_ports(fw, [22, 80]), [22])

    def test_iptables_default_drop_policy(self):
        fw = inside.parse_iptables(IPT_POLICY)
        self.assertEqual(fw["policy"], "DROP")
        self.assertEqual(fw["dropped"], [3306])
        self.assertEqual(inside.blocked_ports(fw, [22, 80, 443]), [22])

    def test_iptables_empty(self):
        fw = inside.parse_iptables("-P INPUT ACCEPT\n")
        self.assertEqual(inside.blocked_ports(fw, [22]), [])

    def test_meminfo(self):
        m = inside.parse_meminfo(MEM)
        self.assertEqual(m["total_mb"], 1953)
        self.assertEqual(m["available_pct"], 15.0)

    def test_os_release(self):
        self.assertEqual(inside.parse_os_release('NAME="Debian GNU/Linux"\nPRETTY_NAME="Debian GNU/Linux 12 (bookworm)"\n'), "Debian GNU/Linux 12 (bookworm)")


class LiveChecks(unittest.TestCase):
    def test_disk_root(self):
        c = inside.disk_check("/")
        self.assertIn(c["status"], ("ok", "warn", "crit"))
        self.assertIn("% used", c["detail"])

    def test_disk_missing_path(self):
        self.assertEqual(inside.disk_check("/no/such/path")["status"], "skip")

    def test_memory_and_load(self):
        self.assertIn("MB available", inside.memory_check()["detail"])
        self.assertIn("CPUs", inside.load_check()["detail"])

    def test_run_shape(self):
        r = inside.run(services=["no-such-service-xyz"], ports=[1], paths=["/"], dns_name="localhost")
        names = [c["check"] for c in r["checks"]]
        self.assertEqual(names[0], "Service no-such-service-xyz")
        self.assertEqual(r["checks"][0]["status"], "crit")
        self.assertIn("DNS resolver", names)
        self.assertEqual([c for c in r["checks"] if c["check"] == "DNS resolver"][0]["status"], "ok")


if __name__ == "__main__":
    unittest.main()
