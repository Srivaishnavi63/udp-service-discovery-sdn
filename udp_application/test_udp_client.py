
import json
import socket

from udp_client import UDPServiceClient


class FakeSocket:

    def __init__(self, *args):
        self.responses = []
        self.sent_messages = []
        self.timeout = None
        self.closed = False

    def settimeout(self, value):
        self.timeout = value

    def sendto(self, data, address):
        self.sent_messages.append((data, address))

    def recvfrom(self, buffer_size):

        if not self.responses:
            raise socket.timeout()

        response = self.responses.pop(0)

        if isinstance(response, Exception):
            raise response

        return response

    def close(self):
        self.closed = True


def test_client_initialization():

    client = UDPServiceClient()

    assert client.registry_address == (
        "127.0.0.1",
        5000
    )

    assert client.retries == 3


def test_discover_services(monkeypatch):

    fake = FakeSocket()

    response = {
        "type": "SERVICE_LIST",
        "service": "echo",
        "status": "OK",
        "instances": [
            {
                "server_id": "server-a",
                "ip": "127.0.0.1",
                "port": 6000
            },
            {
                "server_id": "server-b",
                "ip": "127.0.0.1",
                "port": 6001
            }
        ]
    }

    fake.responses.append(
        (
            json.dumps(response).encode(),
            ("127.0.0.1", 5000)
        )
    )

    monkeypatch.setattr(
        socket,
        "socket",
        lambda *args: fake
    )

    client = UDPServiceClient()

    servers = client.discover_services("echo")

    assert len(servers) == 2
    assert servers[0]["server_id"] == "server-a"
    assert servers[1]["server_id"] == "server-b"


def test_discovery_request_format(monkeypatch):

    fake = FakeSocket()

    response = {
        "type": "SERVICE_LIST",
        "service": "echo",
        "status": "UNAVAILABLE",
        "instances": []
    }

    fake.responses.append(
        (
            json.dumps(response).encode(),
            ("127.0.0.1", 5000)
        )
    )

    monkeypatch.setattr(
        socket,
        "socket",
        lambda *args: fake
    )

    client = UDPServiceClient()

    client.discover_services("echo")

    data, address = fake.sent_messages[0]

    request = json.loads(data.decode())

    assert request["type"] == "DISCOVER"
    assert request["service"] == "echo"


def test_unknown_service(monkeypatch):

    fake = FakeSocket()

    response = {
        "type": "SERVICE_LIST",
        "service": "unknown",
        "status": "UNAVAILABLE",
        "instances": []
    }

    fake.responses.append(
        (
            json.dumps(response).encode(),
            ("127.0.0.1", 5000)
        )
    )

    monkeypatch.setattr(
        socket,
        "socket",
        lambda *args: fake
    )

    client = UDPServiceClient()

    servers = client.discover_services("unknown")

    assert servers == []


def test_registry_timeout(monkeypatch):

    fake = FakeSocket()

    fake.responses = [
        socket.timeout(),
        socket.timeout(),
        socket.timeout()
    ]

    monkeypatch.setattr(
        socket,
        "socket",
        lambda *args: fake
    )

    client = UDPServiceClient(
        retries=3,
        retry_interval=0.1
    )

    servers = client.discover_services("echo")

    assert servers == []
    assert len(fake.sent_messages) == 3


def test_invalid_registry_message(monkeypatch):

    fake = FakeSocket()

    fake.responses.append(
        (
            b"INVALID JSON",
            ("127.0.0.1", 5000)
        )
    )

    monkeypatch.setattr(
        socket,
        "socket",
        lambda *args: fake
    )

    client = UDPServiceClient(retries=1)

    servers = client.discover_services("echo")

    assert servers == []


def test_client_communication(monkeypatch):

    fake = FakeSocket()

    fake.responses.append(
        (
            b"server-a received: Hello",
            ("127.0.0.1", 6000)
        )
    )

    monkeypatch.setattr(
        socket,
        "socket",
        lambda *args: fake
    )

    client = UDPServiceClient()

    server = {
        "server_id": "server-a",
        "ip": "127.0.0.1",
        "port": 6000
    }

    result = client.communicate(
        server,
        "Hello"
    )

    assert result == "server-a received: Hello"

    data, address = fake.sent_messages[0]

    assert data == b"Hello"
    assert address == ("127.0.0.1", 6000)
