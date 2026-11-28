import socket
import json
import argparse
import time


class UDPServiceClient:

    def __init__(
        self,
        registry_host="127.0.0.1",
        registry_port=5000,
        retries=3,
        retry_interval=1
    ):

        self.registry_address = (
            registry_host,
            registry_port
        )

        self.retries = retries
        self.retry_interval = retry_interval

        self.buffer_size = 4096

    def discover_services(self, service):
        """Request available instances from the registry."""

        request = {
            "type": "DISCOVER",
            "service": service
        }

        sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        )

        sock.settimeout(self.retry_interval)

        try:

            for attempt in range(1, self.retries + 1):

                print(
                    f"[DISCOVERY] Attempt {attempt}/{self.retries}"
                )

                try:

                    sock.sendto(
                        json.dumps(request).encode("utf-8"),
                        self.registry_address
                    )

                    data, address = sock.recvfrom(
                        self.buffer_size
                    )

                    if address != self.registry_address:
                        print("[WARNING] Unexpected response source")
                        continue

                    response = json.loads(
                        data.decode("utf-8")
                    )

                    if response.get("type") != "SERVICE_LIST":
                        print("[WARNING] Invalid response type")
                        continue

                    if response.get("service") != service:
                        print("[WARNING] Response service mismatch")
                        continue

                    instances = response.get("instances", [])

                    if not isinstance(instances, list):
                        print("[WARNING] Invalid server list")
                        return []

                    valid_instances = []

                    for instance in instances:

                        if not isinstance(instance, dict):
                            continue

                        ip = instance.get("ip")
                        port = instance.get("port")
                        server_id = instance.get("server_id")

                        if (
                            isinstance(ip, str)
                            and ip
                            and isinstance(port, int)
                            and not isinstance(port, bool)
                            and 1 <= port <= 65535
                            and isinstance(server_id, str)
                            and server_id
                        ):
                            valid_instances.append(instance)

                    return valid_instances

                except socket.timeout:

                    print("[TIMEOUT] Registry did not respond")

                except (json.JSONDecodeError, UnicodeDecodeError):

                    print("[ERROR] Invalid registry message")

            print("[DISCOVERY] All attempts exhausted")

            return []

        finally:
            sock.close()

    def display_servers(self, servers):
        """Display available service instances."""

        print("\n" + "=" * 45)
        print("AVAILABLE SERVICES")
        print("=" * 45)

        for index, server in enumerate(servers, start=1):

            print(
                f"{index}. {server['server_id']}\n"
                f"   IP: {server['ip']}\n"
                f"   Port: {server['port']}"
            )

        print("=" * 45)

    def select_server(self, servers):
        """Allow the user to select a server."""

        while True:

            try:

                choice = int(
                    input("Select a server number: ")
                )

                if 1 <= choice <= len(servers):
                    return servers[choice - 1]

                print("Invalid selection. Try again.")

            except ValueError:
                print("Enter a valid number.")

    def communicate(self, server, message):
        """Send a message to the selected UDP server."""

        sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        )

        sock.settimeout(3)

        try:

            destination = (
                server["ip"],
                server["port"]
            )

            print(
                f"\n[CLIENT] Sending message to "
                f"{server['server_id']}"
            )

            sock.sendto(
                message.encode("utf-8"),
                destination
            )

            data, address = sock.recvfrom(
                self.buffer_size
            )

            print("[CLIENT] Server response:", data.decode("utf-8"))

            return data.decode("utf-8")

        except socket.timeout:

            print("[TIMEOUT] Selected server did not respond")

            return None

        except OSError as error:

            print("[CLIENT ERROR]", error)

            return None

        finally:
            sock.close()

    def run(self, service):

        print("\nUDP SERVICE DISCOVERY CLIENT")

        servers = self.discover_services(service)

        if not servers:

            print(f"No available servers for '{service}'")

            return

        self.display_servers(servers)

        selected = self.select_server(servers)

        print(
            f"\nSelected: {selected['server_id']}"
        )

        message = input("Enter your message: ")

        self.communicate(selected, message)


def main():

    parser = argparse.ArgumentParser(
        description="UDP Service Discovery Client"
    )

    parser.add_argument("--service", default="echo")
    parser.add_argument("--registry-host", default="127.0.0.1")
    parser.add_argument("--registry-port", type=int, default=5000)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--retry-interval", type=float, default=1)

    args = parser.parse_args()

    if args.retries < 1 or args.retry_interval <= 0:
        parser.error("Retries and retry interval must be positive")

    client = UDPServiceClient(
        registry_host=args.registry_host,
        registry_port=args.registry_port,
        retries=args.retries,
        retry_interval=args.retry_interval
    )

    client.run(args.service)


if __name__ == "__main__":
    main()
