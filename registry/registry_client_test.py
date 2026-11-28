
import json
import socket
import time

from config import DEFAULT_SERVICE, REGISTRY_PORT, SERVICE_TIMEOUT


REGISTRY_ADDRESS = ("127.0.0.1", REGISTRY_PORT)


def send_message(sock, message):
    sock.sendto(
        json.dumps(message).encode("utf-8"),
        REGISTRY_ADDRESS,
    )


def discover_service(sock, service):
    request = {
        "type": "DISCOVER",
        "service": service,
        "request_id": f"test-{time.time_ns()}",
    }

    send_message(sock, request)

    data, _ = sock.recvfrom(4096)
    return json.loads(data.decode("utf-8"))


def advertise(sock, server_id, port):
    send_message(sock, {
        "type": "ADVERTISE",
        "service": DEFAULT_SERVICE,
        "server_id": server_id,
        "ip": "127.0.0.1",
        "port": port,
    })


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(5.0)

        print("TEST 1: Register two servers")

        advertise(sock, "server-a", 6001)
        advertise(sock, "server-b", 6002)

        time.sleep(0.2)

        response = discover_service(sock, DEFAULT_SERVICE)

        assert response["status"] == "OK"
        assert len(response["instances"]) == 2

        print("PASS: Both servers were discovered.")

        print("\nTEST 2: Discover an unknown service")

        response = discover_service(sock, "unknown-service")

        assert response["status"] == "UNAVAILABLE"
        assert response["instances"] == []

        print("PASS: Unknown service handled correctly.")

        print(
            f"\nTEST 3: Let server-a expire "
            f"(waiting {SERVICE_TIMEOUT + 2:.0f} seconds)"
        )

        # Keep server-b alive by refreshing its advertisement.
        # Refreshing it once per second prevents its timeout.
        start = time.monotonic()

        while time.monotonic() - start < SERVICE_TIMEOUT + 2:
            advertise(sock, "server-b", 6002)
            time.sleep(1)

        response = discover_service(sock, DEFAULT_SERVICE)

        server_ids = {
            instance["server_id"]
            for instance in response["instances"]
        }

        assert "server-a" not in server_ids
        assert "server-b" in server_ids

        print("PASS: Expired server removed; healthy server retained.")

        print("\nALL TESTS PASSED")


if __name__ == "__main__":
    main()
