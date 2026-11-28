import unittest
from unittest.mock import patch, Mock

from controller.sdn_adapter import SDNAdapter


class TestSDNAdapter(unittest.TestCase):

    def setUp(self):
        self.adapter = SDNAdapter()

    @patch("controller.sdn_adapter.requests.get")
    def test_get_switches(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = [1, 2]
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        result = self.adapter.get_switches()

        self.assertEqual(result, [1, 2])
        mock_get.assert_called_once_with(
            "http://127.0.0.1:8081/stats/switches",
            timeout=5,
        )

    @patch("controller.sdn_adapter.requests.post")
    def test_add_flow(self, mock_post):
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        flow = {"priority": 10, "match": {"in_port": 1}}
        result = self.adapter.add_flow(1, flow)

        self.assertEqual(result["status"], "submitted")
        mock_post.assert_called_once_with(
            "http://127.0.0.1:8081/stats/flowentry/add",
            json={"dpid": 1, **flow},
            timeout=5,
        )

    @patch("controller.sdn_adapter.requests.post")
    def test_delete_flow(self, mock_post):
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        flow = {"priority": 10, "match": {"in_port": 1}}
        result = self.adapter.delete_flow(1, flow)

        self.assertEqual(result["status"], "submitted")
        mock_post.assert_called_once_with(
            "http://127.0.0.1:8081/stats/flowentry/delete",
            json={"dpid": 1, **flow},
            timeout=5,
        )


if __name__ == "__main__":
    unittest.main()
