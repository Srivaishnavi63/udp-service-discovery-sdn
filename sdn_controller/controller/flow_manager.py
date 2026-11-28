
class FlowManager:
    def __init__(self):
        # Store healthy servers for each service
        self.policies = {}

    def update_service_policy(self, service, healthy_instances):
        """Update the list of healthy servers."""
        self.policies[service] = {
            (
                instance["server_id"],
                instance["ip"],
                instance["port"]
            )
            for instance in healthy_instances
        }

        return self.get_service_policy(service)

    def get_service_policy(self, service):
        """Return healthy servers for a service."""
        endpoints = self.policies.get(service, set())

        return [
            {
                "server_id": server_id,
                "ip": ip,
                "port": port
            }
            for server_id, ip, port in sorted(endpoints)
        ]

    def is_server_allowed(self, service, server_id):
        """Check whether a server is in the healthy list."""
        return any(
            endpoint["server_id"] == server_id
            for endpoint in self.get_service_policy(service)
        )
