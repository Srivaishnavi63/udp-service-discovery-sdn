"""Floodlight REST adapter for OpenFlow static-flow rules."""

import os
import requests


class SDNAdapter:
    """Communicate with Floodlight's REST API."""

    def __init__(self, base_url=None, timeout=None):
        self.base_url = (
            base_url
            or os.getenv(
                "FLOODLIGHT_REST_URL",
                "http://127.0.0.1:8080",
            )
        ).rstrip("/")

        self.timeout = timeout or float(
            os.getenv("FLOODLIGHT_TIMEOUT", "5")
        )

    @staticmethod
    def _normalize_dpid(value):
        """Return a Floodlight-compatible DPID string without separators."""

        if isinstance(value, int):
            return f"{value:016x}"

        value = str(value).strip().lower()

        return (
            value.replace(":", "")
            .replace("-", "")
            .replace(".", "")
        )

    def get_switches(self):
        """Return DPIDs of switches currently connected to Floodlight."""

        response = requests.get(
            f"{self.base_url}/wm/core/controller/switches/json",
            timeout=self.timeout,
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, list):
            raise ValueError(
                "Floodlight returned an unexpected switch list"
            )

        switches = []

        for item in data:
            if isinstance(item, dict):
                dpid = item.get("switchDPID") or item.get("dpid")

                if dpid is not None:
                    switches.append(
                        self._normalize_dpid(dpid)
                    )

            elif isinstance(item, (str, int)):
                switches.append(
                    self._normalize_dpid(item)
                )

        return switches

    def add_flow(self, datapath_id, flow):
        """Add or update a static flow entry in Floodlight."""

        name = flow["name"]

        entry = {
            "switch": self._normalize_dpid(datapath_id),
            "name": name,
            "active": "true",
            "priority": str(flow["priority"]),
            **flow["match"],
            "actions": flow["actions"],
        }

        response = requests.post(
            f"{self.base_url}/wm/staticflowpusher/json",
            json=entry,
            timeout=self.timeout,
        )

        response.raise_for_status()

        return {
            "status": "submitted",
            "datapath_id": entry["switch"],
            "name": name,
            "response": response.text,
        }

    def delete_flow(self, datapath_id, flow):
        """Delete a named static flow entry from Floodlight."""

        payload = {
            "switch": self._normalize_dpid(datapath_id),
            "name": flow["name"],
        }

        response = requests.post(
            f"{self.base_url}/wm/staticflowpusher/json",
            json=payload,
            timeout=self.timeout,
        )

        response.raise_for_status()

        return {
            "status": "submitted",
            "datapath_id": payload["switch"],
            "name": payload["name"],
            "response": response.text,
        }