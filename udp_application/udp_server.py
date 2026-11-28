import socket
import json
import threading
import time
import argparse
import signal


class UDPServiceServer:

    def __init__(
        self,
        server_id,
        service,
        host="0.0.0.0",
        advertised_ip="127.0.0.1",
        port=6000,
        registry_host="127.0.0.1",
        registry_port=5000,
        advertisement_interval=2
    ):

        self.server_id = server_id
        self.service = service
        self.host = host
        self.advertised_ip = advertised_ip
        self.port = port

        self.registry_address = (
            registry_host,
            registry_port
        )

        self.advertisement_interval = advertisement_interval

        self.running = threading.Event()
        self.running.set()

        self.server_socket = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        )

        self.registry_socket = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        )

    def advertise(self):
        """Periodically announce server availability."""

        while self.running.is_set():

            message = {
                "type": "ADVERTISE",
                "service": self.service,
                "server_id": self.server_id,
                "ip": self.advertised_ip,
                "port": self.port
            }

            try:
                self.registry_socket.sendto(
                    json.dumps(message).encode("utf-8"),
                    self.registry_address
                )

                print(
                    f"[ADVERTISE] {self.server_id} "
                    f"advertising {self.service}"
                )

            except OSError as error:
                if self.running.is_set():
                    print("[ADVERTISE ERROR]", error)

            self.running.wait(self.advertisement_interval)

    def handle_client(self, data, address):
        """Process a client request and send a response."""

        try:
            request = data.decode("utf-8")

            print(
                f"[REQUEST] Received from {address}: {request}"
            )

            response = (
                f"{self.server_id} received: {request}"
            )

            self.server_socket.sendto(
                response.encode("utf-8"),
                address
            )

            print(f"[RESPONSE] Sent to {address}")

        except (UnicodeDecodeError, OSError) as error:
            print("[CLIENT ERROR]", error)

    def start(self):
        """Start the UDP server and advertisement thread."""

        try:
            self.server_socket.bind(
                (self.host, self.port)
            )

            print("=" * 45)
            print("UDP SERVICE SERVER")
            print("=" * 45)
            print(f"Server ID : {self.server_id}")
            print(f"Service   : {self.service}")
            print(f"Address   : {self.advertised_ip}:{self.port}")
            print("=" * 45)

            advertisement_thread = threading.Thread(
                target=self.advertise,
                daemon=True
            )

            advertisement_thread.start()

            self.server_socket.settimeout(1)

            while self.running.is_set():

                try:
                    data, address = self.server_socket.recvfrom(4096)

                    self.handle_client(data, address)

                except socket.timeout:
                    continue

        except OSError as error:
            print("[SERVER ERROR]", error)

        finally:
            self.stop()

    def stop(self):
        """Withdraw service and close sockets."""

        if not self.running.is_set():
            return

        self.running.clear()

        withdrawal = {
            "type": "WITHDRAW",
            "service": self.service,
            "server_id": self.server_id
        }

        try:
            self.registry_socket.sendto(
                json.dumps(withdrawal).encode("utf-8"),
                self.registry_address
            )

            print(
                f"[WITHDRAW] {self.server_id} "
                "announced shutdown"
            )

        except OSError:
            pass

        self.server_socket.close()
        self.registry_socket.close()

        print("[SERVER] Stopped successfully")


def main():

    parser = argparse.ArgumentParser(
        description="UDP Service Discovery Server"
    )

    parser.add_argument("--server-id", required=True)
    parser.add_argument("--service", default="echo")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--advertised-ip", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--registry-host", default="127.0.0.1")
    parser.add_argument("--registry-port", type=int, default=5000)
    parser.add_argument("--interval", type=float, default=2)

    args = parser.parse_args()

    server = UDPServiceServer(
        server_id=args.server_id,
        service=args.service,
        host=args.host,
        advertised_ip=args.advertised_ip,
        port=args.port,
        registry_host=args.registry_host,
        registry_port=args.registry_port,
        advertisement_interval=args.interval
    )

    def shutdown(signum, frame):
        server.stop()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    server.start()


if __name__ == "__main__":
    main()
