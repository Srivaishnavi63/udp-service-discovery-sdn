"""Bridge service flow specifications to the SDN adapter."""


class FlowIntegrator:
    def __init__(self, adapter):
        self.adapter = adapter

    @staticmethod
    def normalize_dpid(dpid):
        """Normalize a DPID to 16 lowercase hexadecimal characters."""
        return (
            str(dpid)
            .strip()
            .lower()
            .replace(":", "")
            .replace("-", "")
            .replace(".", "")
        )

    def install_service_flows(
        self,
        flows,
        datapath_id,
        output_ports,
    ):
        """
        Submit flow rules to a switch.

        output_ports maps server IDs to Mininet switch ports.
        """

        if (
            not isinstance(datapath_id, (str, int))
            or not str(datapath_id).strip()
        ):
            raise ValueError(
                "datapath_id must be a non-empty DPID"
            )

        if not isinstance(output_ports, dict):
            raise ValueError(
                "output_ports must be a dictionary"
            )

        connected_switches = self.adapter.get_switches()

        normalized_dpid = self.normalize_dpid(datapath_id)

        normalized_connected_switches = {
            self.normalize_dpid(switch)
            for switch in connected_switches
        }

        if normalized_dpid not in normalized_connected_switches:
            raise RuntimeError(
                "The requested switch is not connected to Floodlight. "
                f"Requested DPID: {normalized_dpid}. "
                f"Connected DPIDs: {normalized_connected_switches}"
            )

        results = []

        for flow in flows:
            server_id = flow["server_id"]

            output_port = output_ports.get(server_id)

            if (
                type(output_port) is not int
                or output_port <= 0
            ):
                raise ValueError(
                    "A valid output port is required for "
                    + server_id
                )

            match = dict(flow["match"])

            result = self.adapter.add_flow(
                datapath_id,
                {
                    "name": flow["name"],
                    "priority": flow["priority"],
                    "match": match,
                    "actions": f"output={output_port}",
                },
            )

            results.append(result)

        return results
