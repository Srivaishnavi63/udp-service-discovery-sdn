"""Build IPv4 UDP destination rules for service-discovery policies."""

import ipaddress
import re


def build_service_flows(
    service,
    healthy_instances,
    priority=100,
):
    if (
        not isinstance(service, str)
        or not service.strip()
    ):
        raise ValueError(
            "service must be a non-empty string"
        )

    if not isinstance(healthy_instances, list):
        raise ValueError(
            "healthy_instances must be a list"
        )

    if (
        type(priority) is not int
        or not 1 <= priority <= 65535
    ):
        raise ValueError(
            "priority must be between 1 and 65535"
        )

    safe_service = re.sub(
        r"[^A-Za-z0-9_.-]",
        "_",
        service,
    )

    flows = []

    for instance in healthy_instances:
        if not isinstance(instance, dict):
            raise ValueError(
                "each instance must be an object"
            )

        server_id = instance.get("server_id")
        ip = instance.get("ip")
        port = instance.get("port")

        if (
            not isinstance(server_id, str)
            or not server_id.strip()
        ):
            raise ValueError(
                "server_id must be a non-empty string"
            )

        try:
            ip = str(ipaddress.IPv4Address(ip))

        except (
            ipaddress.AddressValueError,
            TypeError,
        ):
            raise ValueError(
                "each instance must have a valid IPv4 address"
            )

        if (
            type(port) is not int
            or not 1 <= port <= 65535
        ):
            raise ValueError(
                "each instance must have a valid UDP port"
            )

        safe_server = re.sub(
            r"[^A-Za-z0-9_.-]",
            "_",
            server_id,
        )

        flows.append(
            {
                "name": (
                    f"sdn-{safe_service}-{safe_server}"
                ),
                "service": service,
                "server_id": server_id,
                "priority": priority,
                "match": {
                    "eth_type": "0x0800",
                    "ip_proto": "UDP",
                    "ipv4_dst": ip,
                    "udp_dst": str(port),
                },
            }
        )

    return flows