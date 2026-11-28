"""HTTP API used by the service registry to update Floodlight policies."""

from flask import Flask, request, jsonify

from flow_manager import FlowManager
from sdn_adapter import SDNAdapter
from flow_policy import build_service_flows
from flow_integrator import FlowIntegrator


app = Flask(__name__)

flow_manager = FlowManager()
sdn_adapter = SDNAdapter()
flow_integrator = FlowIntegrator(sdn_adapter)


# Match these IDs to the actual server IDs and switch ports in Mininet.
#
# In topology/service_topology.py, the expected host-link order is:
# registry = 1
# server1  = 2
# server2  = 3
# client1  = 4
# client2  = 5
#
# These values must match your actual topology and server IDs.

OUTPUT_PORTS = {
    "server-a": 2,
    "server-b": 3,
    "server1": 2,
    "server2": 3,
}


@app.route("/service-status", methods=["POST"])
def update_service_status():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(
            {"error": "Expected a JSON object"}
        ), 400

    service = data.get("service")
    server_id = data.get("server_id")
    status = data.get("status")
    ip = data.get("ip")
    port = data.get("port")

    if (
        not isinstance(service, str)
        or not service.strip()
    ):
        return jsonify(
            {"error": "Invalid service"}
        ), 400

    if (
        not isinstance(server_id, str)
        or not server_id.strip()
    ):
        return jsonify(
            {"error": "Invalid server_id"}
        ), 400

    if status not in (
        "AVAILABLE",
        "UNAVAILABLE",
    ):
        return jsonify(
            {"error": "Invalid status"}
        ), 400

    if (
        not isinstance(ip, str)
        or not ip.strip()
    ):
        return jsonify(
            {"error": "Invalid IP address"}
        ), 400

    if (
        type(port) is not int
        or not 1 <= port <= 65535
    ):
        return jsonify(
            {"error": "Invalid port"}
        ), 400

    app.logger.info(
        "Service status: service=%s server=%s "
        "status=%s endpoint=%s:%s",
        service,
        server_id,
        status,
        ip,
        port,
    )

    return jsonify(
        {
            "status": "OK",
            "service": service,
            "server_id": server_id,
            "availability": status,
        }
    )


@app.route("/service-policy", methods=["POST"])
def update_service_policy():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(
            {"error": "Expected a JSON object"}
        ), 400

    service = data.get("service")
    healthy_instances = data.get(
        "healthy_instances"
    )

    if (
        not isinstance(service, str)
        or not service.strip()
    ):
        return jsonify(
            {"error": "A valid service name is required"}
        ), 400

    if not isinstance(healthy_instances, list):
        return jsonify(
            {"error": "healthy_instances must be a list"}
        ), 400

    for instance in healthy_instances:
        if not isinstance(instance, dict):
            return jsonify(
                {"error": "Each instance must be an object"}
            ), 400

        if not all(
            key in instance
            for key in (
                "server_id",
                "ip",
                "port",
            )
        ):
            return jsonify(
                {
                    "error": (
                        "Each instance needs "
                        "server_id, ip, and port"
                    )
                }
            ), 400

        if (
            not isinstance(instance["server_id"], str)
            or not instance["server_id"].strip()
        ):
            return jsonify(
                {"error": "Invalid server_id"}
            ), 400

        if (
            not isinstance(instance["ip"], str)
            or not instance["ip"].strip()
        ):
            return jsonify(
                {"error": "Invalid IP address"}
            ), 400

        if (
            type(instance["port"]) is not int
            or not 1 <= instance["port"] <= 65535
        ):
            return jsonify(
                {"error": "Invalid port"}
            ), 400

    # Save the service's healthy server list.
    policy = flow_manager.update_service_policy(
        service,
        healthy_instances,
    )

    openflow_status = "controller_unavailable"
    installed_flows = []

    try:
        switches = sdn_adapter.get_switches()

        if not switches:
            openflow_status = "no_connected_switch"

        else:
            # Use the first connected switch.
            # This assumes a single-switch Mininet topology.
            datapath_id = switches[0]

            flows = build_service_flows(
                service,
                policy,
            )

            installed_flows = (
                flow_integrator.install_service_flows(
                    flows,
                    datapath_id,
                    OUTPUT_PORTS,
                )
            )

            openflow_status = "flows_submitted"

    except Exception as exc:
        app.logger.exception(
            "Floodlight flow update failed: %s",
            exc,
        )

        openflow_status = "controller_unavailable"

    return jsonify(
        {
            "status": "OK",
            "service": service,
            "healthy_instances": policy,
            "openflow_status": openflow_status,
            "installed_flows": installed_flows,
        }
    )


@app.route(
    "/service-policy/<service>",
    methods=["GET"],
)
def get_service_policy(service):
    return jsonify(
        {
            "service": service,
            "healthy_instances": (
                flow_manager.get_service_policy(service)
            ),
        }
    )


@app.route("/health", methods=["GET"])
def health():
    return jsonify(
        {"status": "running"}
    )


if __name__ == "__main__":
    # Registry's config currently targets 127.0.0.1:8080.
    app.run(
        host="127.0.0.1",
        port=5001,
        debug=False,
    )
