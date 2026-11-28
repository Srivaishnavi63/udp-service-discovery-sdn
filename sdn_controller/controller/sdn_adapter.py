"""REST adapter for the Floodlight SDN controller."""

import os

import requests


class SDNAdapter:
    def __init__(self, base_url=None, timeout=5):
        self.base_url = (
            base_url
            or os.getenv(
                "CONTROLLER_API_URL",
                "http://127.0.0.1:8080",
            )
        ).rstrip("/")

        self.timeout = timeout

    @staticmethod
    def normalize_dpid(dpid):
        """Normalize a switch DPID to Floodlight's colon-separated format."""
        value = str(dpid).strip().lower()

        # Floodlight reports DPIDs as 8 colon-separated byte pairs.
        if ":" in value:
            return value

        # Convert a 16-character hexadecimal DPID into colon-separated pairs.
        value = (
            value
            .replace("-", "")
            .replace(".", "")
        )

        if len(value) == 16:
            return ":".join(value[i:i + 2] for i in range(0, 16, 2))

        return value

    @staticmethod
    def normalize_match(match):
        """Convert protocol names to numeric IDs accepted by Floodlight."""
        normalized = dict(match)

        if "ip_proto" in normalized:
            protocol = str(normalized["ip_proto"]).strip().upper()

            protocol_numbers = {
                "UDP": "17",
                "TCP": "6",
                "ICMP": "1",
            }

            normalized["ip_proto"] = protocol_numbers.get(
                protocol,
                protocol,
            )

        return normalized

    def get_switches(self):
        """Get connected switch DPIDs from Floodlight."""
        url = (
            f"{self.base_url}"
            "/wm/core/controller/switches/json"
        )

        response = requests.get(
            url,
            timeout=self.timeout,
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, list):
            raise ValueError(
                "Unexpected response from Floodlight switch endpoint"
            )

        switches = []

        for item in data:
            if not isinstance(item, dict):
                continue

            dpid = item.get("switchDPID") or item.get("dpid")

            if dpid is not None:
                switches.append(self.normalize_dpid(dpid))

        return switches

    def add_flow(self, datapath_id, flow):
        """Submit a static flow entry to Floodlight."""
        match = self.normalize_match(flow.get("match", {}))

        entry = {
            "switch": self.normalize_dpid(datapath_id),
            "name": flow["name"],
            "active": "true",
            "priority": str(flow["priority"]),
            **match,
            "actions": flow["actions"],
        }

        url = (
            f"{self.base_url}"
            "/wm/staticflowpusher/json"
        )

        print("Flow payload being sent to Floodlight:", entry)

        response = requests.post(
            url,
            json=entry,
            timeout=self.timeout,
        )

        print("Floodlight response status:", response.status_code)
        print("Floodlight response body:", response.text)

        response.raise_for_status()

        return {
            "name": flow["name"],
            "switch": entry["switch"],
            "response": response.text,
        }
