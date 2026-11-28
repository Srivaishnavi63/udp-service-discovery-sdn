import unittest

from controller.controller_app import app, flow_manager


class TestRegistryDiscovery(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()
        flow_manager.policies.clear()

    def test_client_discovers_healthy_servers(self):
        # Register the currently healthy service endpoints
        update = self.client.post(
            "/service-policy",
            json={
                "service": "echo",
                "healthy_instances": [
                    {
                        "server_id": "server-a",
                        "ip": "10.0.0.2",
                        "port": 6000,
                    },
                    {
                        "server_id": "server-b",
                        "ip": "10.0.0.3",
                        "port": 6000,
                    },
                ],
            },
        )

        self.assertEqual(update.status_code, 200)

        # Client discovers the healthy endpoints
        response = self.client.get("/service-policy/echo")

        self.assertEqual(response.status_code, 200)

        data = response.get_json()
        self.assertEqual(data["service"], "echo")
        self.assertEqual(len(data["healthy_instances"]), 2)

        endpoints = {
            (server["ip"], server["port"])
            for server in data["healthy_instances"]
        }

        self.assertEqual(
            endpoints,
            {("10.0.0.2", 6000), ("10.0.0.3", 6000)},
        )


if __name__ == "__main__":
    unittest.main()
