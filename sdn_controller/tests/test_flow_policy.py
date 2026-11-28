import unittest

from controller.flow_policy import build_service_flows


class TestFlowPolicy(unittest.TestCase):

    def test_build_udp_rule(self):
        flows = build_service_flows(
            "echo",
            [{"server_id": "server-b", "ip": "10.0.0.3", "port": 6000}],
        )

        self.assertEqual(len(flows), 1)
        self.assertEqual(flows[0]["server_id"], "server-b")
        self.assertEqual(flows[0]["match"]["ipv4_dst"], "10.0.0.3")
        self.assertEqual(flows[0]["match"]["udp_dst"], 6000)
        self.assertEqual(flows[0]["match"]["ip_proto"], 17)

    def test_empty_healthy_instances(self):
        self.assertEqual(build_service_flows("echo", []), [])

    def test_reject_invalid_ip(self):
        with self.assertRaises(ValueError):
            build_service_flows(
                "echo",
                [{"server_id": "server-b", "ip": "invalid", "port": 6000}],
            )

    def test_reject_invalid_port(self):
        with self.assertRaises(ValueError):
            build_service_flows(
                "echo",
                [{"server_id": "server-b", "ip": "10.0.0.3", "port": 70000}],
            )

    def test_reject_invalid_priority(self):
        with self.assertRaises(ValueError):
            build_service_flows("echo", [], priority=0)


if __name__ == "__main__":
    unittest.main()
