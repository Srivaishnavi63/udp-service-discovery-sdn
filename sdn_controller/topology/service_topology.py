"""
Mininet topology for the UDP service-discovery SDN project.

Hosts:
  Registry: 10.0.0.10
  Server A: 10.0.0.2
  Server B: 10.0.0.3
  Client A: 10.0.0.4
  Client B: 10.0.0.5
"""

from mininet.topo import Topo


class ServiceDiscoveryTopo(Topo):
    def build(self):
        # One OpenFlow-capable switch
        switch = self.addSwitch("s1", protocols="OpenFlow13")

        # Service registry and service servers
        registry = self.addHost(
            "registry", ip="10.0.0.10/24"
        )
        server_a = self.addHost(
            "server1", ip="10.0.0.2/24"
        )
        server_b = self.addHost(
            "server2", ip="10.0.0.3/24"
        )

        # Clients
        client_a = self.addHost(
            "client1", ip="10.0.0.4/24"
        )
        client_b = self.addHost(
            "client2", ip="10.0.0.5/24"
        )

        # Connect every host to the switch
        for host in (
            registry,
            server_a,
            server_b,
            client_a,
            client_b,
        ):
            self.addLink(host, switch)


topos = {
    "service_discovery": lambda: ServiceDiscoveryTopo()
}
