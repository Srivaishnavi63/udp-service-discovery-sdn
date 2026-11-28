import json
import socket

from udp_server import UDPServiceServer


class FakeSocket:

    def __init__(self, *args):
        self.sent_messages = []
        self.bound_address = None
        self.closed = False

    def bind(self, address):
        self.bound_address = address

    def sendto(self, data, address):
        self.sent_messages.append((data, address))

    def close(self):
        self.closed = True

    def settimeout(self, value):
        pass


def test_server_initialization(monkeypatch):

    monkeypatch.setattr(
        socket,
        "socket",
        FakeSocket
    )

    server = UDPServiceServer(
        server_id="server-a",
        service="echo",
        port=6000
    )

    assert server.server_id == "server-a"
    assert server.service == "echo"
    assert server.port == 6000


def test_server_binds_to_port(monkeypatch):

    monkeypatch.setattr(
        socket,
        "socket",
        FakeSocket
    )

    server = UDPServiceServer(
        server_id="server-a",
        service="echo",
        port=6000
    )

    server.server_socket.bind(
        (server.host, server.port)
    )

    assert server.server_socket.bound_address == (
        "0.0.0.0",
        6000
    )


def test_server_advertisement(monkeypatch):

    monkeypatch.setattr(
        socket,
        "socket",
        FakeSocket
    )

    server = UDPServiceServer(
        server_id="server-a",
        service="echo",
        advertised_ip="127.0.0.1",
        port=6000
    )

    class FakeRunning:

        def __init__(self):
            self.calls = 0

        def is_set(self):
            return self.calls == 0

        def wait(self, interval):
            self.calls += 1

    server.running = FakeRunning()

    server.advertise()

    data, address = server.registry_socket.sent_messages[0]

    message = json.loads(data.decode())

    assert message["type"] == "ADVERTISE"
    assert message["service"] == "echo"
    assert message["server_id"] == "server-a"
    assert message["port"] == 6000


def test_server_responds_to_client(monkeypatch):

    monkeypatch.setattr(
        socket,
        "socket",
        FakeSocket
    )

    server = UDPServiceServer(
        server_id="server-a",
        service="echo",
        port=6000
    )

    client_address = ("127.0.0.1", 7000)

    server.handle_client(
        b"Hello Server",
        client_address
    )

    data, address = server.server_socket.sent_messages[0]

    assert address == client_address
    assert data.decode() == "server-a received: Hello Server"


def test_server_withdrawal(monkeypatch):

    monkeypatch.setattr(
        socket,
        "socket",
        FakeSocket
    )

    server = UDPServiceServer(
        server_id="server-a",
        service="echo",
        port=6000
    )

    server.stop()

    data, address = server.registry_socket.sent_messages[0]

    message = json.loads(data.decode())

    assert message["type"] == "WITHDRAW"
    assert message["server_id"] == "server-a"
    assert message["service"] == "echo"

    assert server.server_socket.closed
    assert server.registry_socket.closed
