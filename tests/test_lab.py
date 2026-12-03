import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("scenarios", ROOT / "lab" / "scenarios.py")
scenarios = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scenarios)

from vpscheck import macros  # noqa: E402
from vpscheck.verdict import LAYER_ORDER  # noqa: E402


class Lab(unittest.TestCase):
    def test_every_scenario_is_complete(self):
        ids = [m["id"] for m in macros.MACROS]
        for s in scenarios.SCENARIOS:
            self.assertIn(s["expect_reach"], LAYER_ORDER, s["id"])
            self.assertIn(s["macro"], ids, s["id"])
            if s["host"]:
                self.assertIn(s["host"], scenarios.HOSTS)
                self.assertTrue(s.get("brk") or s.get("host_brk"), s["id"])
                self.assertTrue(s.get("fix") or s.get("host_fix"), s["id"])

    def test_the_lab_covers_each_outside_layer(self):
        layers = {s["expect_reach"] for s in scenarios.SCENARIOS}
        self.assertTrue({"dns", "network", "firewall", "service", "client"} <= layers)

    def test_compose_hosts_match(self):
        compose = (ROOT / "lab" / "docker-compose.yml").read_text()
        for host, ip in scenarios.HOSTS.items():
            self.assertIn(f"container_name: {host}", compose)
            self.assertIn(ip, compose)
        self.assertIn("ubuntu:24.04", compose)
        self.assertIn("debian:12", compose)


if __name__ == "__main__":
    unittest.main()
