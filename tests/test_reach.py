import socket
import unittest

from vpscheck import reach


class Ping(unittest.TestCase):
    def test_parse_linux_ping(self):
        out = """5 packets transmitted, 5 received, 0% packet loss, time 4005ms
rtt min/avg/max/mdev = 200.210/200.388/200.611/0.134 ms"""
        self.assertEqual(reach.parse_ping(out), {"sent": 5, "received": 5, "avg_ms": 200.388, "max_ms": 200.611})

    def test_parse_total_loss(self):
        out = "4 packets transmitted, 0 received, +4 errors, 100% packet loss, time 3060ms"
        self.assertEqual(reach.parse_ping(out), {"sent": 4, "received": 0, "avg_ms": None, "max_ms": None})


class Local(unittest.TestCase):
    def test_literal_ip_resolves_without_dns(self):
        r = reach.resolve("127.0.0.1")
        self.assertTrue(r["ok"] and r["literal"])

    def test_invalid_name_fails(self):
        r = reach.resolve("vps.example.invalid")
        self.assertFalse(r["ok"])
        self.assertTrue(r["error"])

    def test_open_and_refused(self):
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]
        try:
            self.assertEqual(reach.tcp_check("127.0.0.1", port)["state"], "open")
        finally:
            srv.close()
        self.assertEqual(reach.tcp_check("127.0.0.1", port, timeout=1)["state"], "refused")

    def test_tls_on_a_plain_port_fails_cleanly(self):
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        port = srv.getsockname()[1]
        srv.close()
        t = reach.tls_check("127.0.0.1", "127.0.0.1", port, timeout=1)
        self.assertFalse(t["ok"])
        self.assertIn("no TLS handshake", t["error"])

    def test_run_stops_when_dns_fails(self):
        r = reach.run("vps.example.invalid", [22])
        self.assertIsNone(r["ip"])
        self.assertEqual(r["ports"], [])


if __name__ == "__main__":
    unittest.main()
