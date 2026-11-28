import unittest
from unittest.mock import Mock

from controller.flow_integrator import FlowIntegrator


class TestFlowIntegrator(unittest.TestCase):

    def setUp(self):
        self.adapter = Mock()
        self.adapter.get_switches.return_value = [1]
        self.adapter.add_flow.return_value = {
            "status": "submitted",
            "datapath_id": 1,
        }
        self.integrator = FlowIntegrator(self.adapter)

        self.flows = [{
            "service": "echo",
            "server_id": "server-b",
            "priority": 100,
            "match": {
                "eth_type": 2048,
                "ip_proto": 17,
                "ipv4_dst": "10.0.0.3",
                "udp_dst": 6000,
            },
        }]

    def test_installs_rule_on_connected_switch(self):
        result = self.integrator.install_service_flows(
            self.flows, 1, {"server-b": 3}
        )

        self.assertEqual(result[0]["status"], "submitted")
        self.adapter.add_flow.assert_called_once_with(
            1,
            {
                "priority": 100,
                "match": self.flows[0]["match"],
                "actions": [{"type": "OUTPUT", "port": 3}],
            },
        )

    def test_rejects_unknown_switch(self):
        with self.assertRaises(RuntimeError):
            self.integrator.install_service_flows(
                self.flows, 2, {"server-b": 3}
            )

        self.adapter.add_flow.assert_not_called()

    def test_rejects_missing_output_port(self):
        with self.assertRaises(ValueError):
            self.integrator.install_service_flows(self.flows, 1, {})

        self.adapter.add_flow.assert_not_called()

    def test_rejects_invalid_output_port(self):
        with self.assertRaises(ValueError):
            self.integrator.install_service_flows(
                self.flows, 1, {"server-b": 0}
            )

        self.adapter.add_flow.assert_not_called()


if __name__ == "__main__":
    unittest.main()
