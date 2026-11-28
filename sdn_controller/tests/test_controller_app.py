import unittest
from unittest.mock import patch
from controller.controller_app import app


class TestControllerAPI(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "running")

    @patch("controller.controller_app.sdn_adapter.get_switches")
    def test_policy_when_sdn_controller_unavailable(self, mock_switches):
        mock_switches.side_effect = ConnectionError("Controller unavailable")

        response = self.client.post(
            "/service-policy",
            json={
                "service": "echo",
                "healthy_instances": [
                    {
                        "server_id": "server-b",
                        "ip": "10.0.0.3",
                        "port": 6000
                    }
                ]
            }
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "OK")
        self.assertEqual(data["openflow_status"], "controller_unavailable")
        self.assertEqual(data["healthy_instances"][0]["server_id"], "server-b")

    def test_reject_invalid_policy(self):
        response = self.client.post(
            "/service-policy",
            json={"service": "", "healthy_instances": []}
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
