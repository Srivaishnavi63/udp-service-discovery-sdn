
"""
UDP Service Discovery Registry.

Responsibilities:
1. Receive server advertisements.
2. Maintain a registry of available services.
3. Answer client discovery requests.
4. Detect servers that stop advertising.
5. Notify the SDN controller about availability changes.
"""

import json
import logging
import socket
import time

from config import (
    REGISTRY_BIND_HOST,
    REGISTRY_PORT,
    REGISTRY_SCAN_INTERVAL,
    SERVICE_TIMEOUT,
)

from sdn_adapter import (
    notify_service_status,
    apply_service_policy,
)


# Configure logging so we can see what the registry is doing.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


class ServiceRegistry:

    def __init__(self):
        # Each entry is identified by (service name, server ID).
        self.services = {}

        # Create a UDP socket.
        self.socket = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM,
        )

        # Allow the socket to reuse its address when restarting.
        self.socket.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1,
        )

        # Listen for UDP messages on the configured port.
        self.socket.bind(
            (REGISTRY_BIND_HOST, REGISTRY_PORT)
        )

        # Wake up periodically to check for failed servers.
        self.socket.settimeout(REGISTRY_SCAN_INTERVAL)

        logger.info(
            "Registry listening on %s:%s",
            REGISTRY_BIND_HOST,
            REGISTRY_PORT,
        )

    def register_service(self, service, server_id, ip, port):
        """Register a server or refresh its advertisement time."""

        key = (service, server_id)
        now = time.monotonic()

        existing = self.services.get(key)

        # Remember whether this instance was already available.
        was_available = (
            existing is not None
            and existing["available"]
        )

        self.services[key] = {
            "service": service,
            "server_id": server_id,
            "ip": ip,
            "port": port,
            "last_seen": now,
            "available": True,
        }

        # Notify the controller only when availability changes.
        if not was_available:
            logger.info(
                "Service available: %s, server=%s, endpoint=%s:%s",
                service, server_id, ip, port,
            )

            notify_service_status(
                service, server_id, "AVAILABLE", ip, port
            )

            self.update_service_policy(service)

    def withdraw_service(self, service, server_id):
        """Mark a server unavailable."""

        key = (service, server_id)
        instance = self.services.get(key)

        if instance is None or not instance["available"]:
            return

        instance["available"] = False

        logger.warning(
            "Service unavailable: %s, server=%s",
            service, server_id,
        )

        notify_service_status(
            service,
            server_id,
            "UNAVAILABLE",
            instance["ip"],
            instance["port"],
        )

        self.update_service_policy(service)

    def expire_services(self):
        """Detect servers that have stopped advertising."""

        now = time.monotonic()
        expired = []

        for key, instance in self.services.items():
            elapsed = now - instance["last_seen"]

            if (
                instance["available"]
                and elapsed >= SERVICE_TIMEOUT
            ):
                expired.append(key)

        for service, server_id in expired:
            logger.warning(
                "Advertisement timeout: %s, server=%s",
                service, server_id,
            )

            self.withdraw_service(service, server_id)

    def discover_service(self, service):
        """Return all currently available instances."""

        return [
            {
                "server_id": instance["server_id"],
                "ip": instance["ip"],
                "port": instance["port"],
            }
            for instance in self.services.values()
            if (
                instance["service"] == service
                and instance["available"]
            )
        ]

    def update_service_policy(self, service):
        """Send the current healthy instances to the SDN controller."""

        healthy_instances = self.discover_service(service)

        apply_service_policy(
            service,
            healthy_instances,
        )

    def handle_message(self, message, sender):
        """Validate and handle one incoming UDP message."""

        if not isinstance(message, dict):
            logger.warning("Rejected message: expected a JSON object")
            return

        message_type = message.get("type")

        # Handle a server advertisement.
        if message_type == "ADVERTISE":

            service = message.get("service")
            server_id = message.get("server_id")
            ip = message.get("ip")
            port = message.get("port")

            if (
                not isinstance(service, str)
                or not service
                or not isinstance(server_id, str)
                or not server_id
                or not isinstance(ip, str)
                or not ip
                or type(port) is not int
                or not 1 <= port <= 65535
            ):
                logger.warning("Rejected invalid ADVERTISE message")
                return

            # Validate the IP address format.
            try:
                socket.inet_aton(ip)
            except OSError:
                logger.warning("Rejected advertisement with invalid IP")
                return

            # Basic protection against a server claiming a different IP.
            # The actual sender IP must match the advertised IP.
            if sender[0] != ip:
                logger.warning(
                    "Rejected advertisement: sender IP does not match"
                )
                return

            self.register_service(
                service, server_id, ip, port
            )

        # Handle a server voluntarily leaving.
        elif message_type == "WITHDRAW":

            service = message.get("service")
            server_id = message.get("server_id")

            if (
                not isinstance(service, str)
                or not isinstance(server_id, str)
            ):
                logger.warning("Rejected invalid WITHDRAW message")
                return

            instance = self.services.get((service, server_id))

            if instance is None:
                return

            if sender[0] != instance["ip"]:
                logger.warning("Rejected WITHDRAW from an unknown IP")
                return

            self.withdraw_service(service, server_id)

        # Handle a client's discovery request.
        elif message_type == "DISCOVER":

            service = message.get("service")
            request_id = message.get("request_id")

            if (
                not isinstance(service, str)
                or not service
                or not isinstance(request_id, str)
            ):
                logger.warning("Rejected invalid DISCOVER message")
                return

            instances = self.discover_service(service)

            response = {
                "type": "SERVICE_LIST",
                "service": service,
                "request_id": request_id,
                "status": "OK" if instances else "UNAVAILABLE",
                "instances": instances,
            }

            self.socket.sendto(
                json.dumps(response).encode("utf-8"),
                sender,
            )

            logger.info(
                "Discovery: service=%s, available_instances=%d",
                service, len(instances),
            )

        else:
            logger.warning(
                "Rejected unknown message type: %r",
                message_type,
            )

    def run(self):
        """Keep the registry running until interrupted."""

        logger.info("Service registry started")

        try:
            while True:

                try:
                    data, sender = self.socket.recvfrom(4096)

                    try:
                        message = json.loads(
                            data.decode("utf-8")
                        )
                    except (
                        UnicodeDecodeError,
                        json.JSONDecodeError,
                    ):
                        logger.warning("Rejected malformed JSON")
                        continue

                    self.handle_message(message, sender)

                except socket.timeout:
                    # No packet arrived during this interval.
                    # Continue to the timeout check below.
                    pass

                self.expire_services()

        except KeyboardInterrupt:
            logger.info("Registry shutting down")

        finally:
            self.socket.close()


if __name__ == "__main__":
    registry = ServiceRegistry()
    registry.run()
