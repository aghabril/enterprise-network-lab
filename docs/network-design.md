# Enterprise Network Design

## 1. Objectives and requirements

This project implements a small enterprise campus network in GNS3. Its objectives are to provide departmental segmentation, centralized network and application services, controlled inter-VLAN communication and Internet access, and to demonstrate practical configuration, validation and troubleshooting.

| Department | Estimated devices | Requirements |
|---|---:|---|
| Sales | 20 | DHCP, internal DNS, shared files and Internet access |
| Engineering | 40 | Shared corporate services plus an internal web server and SFTP |
| Administration | 15 | DHCP, internal DNS, shared files and Internet access |
| Servers | 8 | Static addresses and controlled access to infrastructure services |
| IT/Management | 8 | Broad diagnostic and management connectivity, including switch management |
| Guest | 40 | DHCP, public DNS and Internet access; no other internal services |

The simulated network uses representative endpoints rather than deploying the full estimated number of devices. The address plan accommodates the requirements; physical switch port capacity is not modeled at full scale.

## 2. Logical topology

![Logical topology](../diagrams/logical-topology.png)

The design uses a two-tier collapsed-core architecture. DSW1 combines distribution and core functions, providing inter-VLAN routing and policy enforcement. Three access switches connect endpoint devices to the appropriate VLANs. R1 provides WAN connectivity and PAT.

![Implemented GNS3 topology](../diagrams/gns3-enterprise-network-lab.png)

| Device | Role |
|---|---|
| R1 | WAN edge router, static campus route and PAT |
| DSW1 | Layer 3 distribution switch, VLAN gateways, DHCP relay and ACLs |
| ASW1 | Engineering access switch |
| ASW2 | Sales and Administration access switch |
| ASW3 | Servers, IT/Management and Guest access switch |
| SRV1 | Central DHCP, DNS and shared files |
| SRV2 | Engineering web and SFTP services |
| Campus-Client | Relocatable Linux test endpoint |
| GNS3 NAT | Simulated upstream ISP and external connectivity |

The exported topology contains 18 nodes and 17 links: one router, four switches, three Docker containers, nine VPCS endpoints and one NAT node. The Campus-Client is normally attached to the Engineering VLAN and can be moved between VLANs during validation.

### Layer 2 design

The distribution-to-access links are IEEE 802.1Q trunks with explicit allowed VLAN lists.

| DSW1 port | Access switch | Access switch port | Allowed VLANs |
|---|---|---|---|
| Ethernet0/0 | ASW1 | Ethernet0/0 | 102, 120 |
| Ethernet0/1 | ASW2 | Ethernet0/0 | 101, 103, 120 |
| Ethernet0/2 | ASW3 | Ethernet0/0 | 110, 120, 130 |

VLAN 120 is carried on all trunks for switch management. Endpoints use access ports assigned to their respective VLANs. The switches use rapid PVST+. There are no redundant inter-switch links in this topology.

Same-VLAN traffic is switched at Layer 2 and does not require routing through the SVI, including when endpoints in the same VLAN are connected to different switches.

## 3. Layer 3 architecture

The campus uses the private address block `10.10.0.0/24`, subdivided into six departmental VLANs and a routed /30 transit link. DSW1 hosts each VLAN gateway as an SVI.

See the [addressing plan](addressing-plan.md) for subnet sizes, DHCP pools and static infrastructure assignments.

### Static routing

| Device | Destination | Next hop / interface |
|---|---|---|
| R1 | 10.10.0.0/24 | 10.10.0.226 (DSW1) |
| R1 | 0.0.0.0/0 | DHCP-learned upstream gateway |
| DSW1 | 0.0.0.0/0 | 10.10.0.225 (R1) |
| DSW1 | 10.10.0.0/24 | Null0 |
| ASW1, ASW2, ASW3 | 0.0.0.0/0 | 10.10.0.209 (DSW1 management SVI) |

The six directly connected VLAN prefixes and the transit subnet are more specific than the discard route on DSW1. The Null0 route prevents a packet destined to unused campus address space from being passed back and forth by the default route on DSW1 and summary route on R1.

**Static routing rationale:** The topology has a single internal routed transit link and no alternate paths. Static routing provides predictable forwarding, straightforward verification and troubleshooting without introducing unnecessary routing-protocol complexity.

The access switches use their management SVIs and a static default route. The IOL-L2 image exhibited unexpected default-gateway behavior when IP routing was disabled; enabling routing and installing a static default route resolved it. See [troubleshooting](troubleshooting.md).

### WAN connectivity and PAT

R1 Ethernet0/0 connects to the GNS3 NAT node and obtains its address and upstream default route through DHCP. Ethernet1/0 connects to DSW1 over `10.10.0.224/30`.

| R1 interface | Function | Addressing |
|---|---|---|
| Ethernet0/0 | NAT outside | DHCP |
| Ethernet1/0 | NAT inside | 10.10.0.225/30 |

PAT overload translates eligible traffic from the campus /24 to the WAN interface address. The GNS3 NAT node provides an additional upstream translation to the host's external network; this is a simulated ISP, not a separately configured provider router.

The separation of distribution and WAN-edge functions keeps campus routing and policy separate from upstream addressing and NAT. A single device could perform both functions in a small network, but the split provides clearer roles and a structure that can be extended later.

## 4. Linux services

Ubuntu 24.04-based Docker images provide persistent, reproducible service environments. Applications are installed in custom images; per-node persistent directories retain service configuration and data.

| Service | Host | Address / transport | Function |
|---|---|---|---|
| Kea DHCPv4 | SRV1 | 10.10.0.194, UDP 67/68 | Central address allocation |
| BIND9 | SRV1 | 10.10.0.194, UDP/TCP 53 | Internal forward/reverse DNS and external resolution |
| Samba | SRV1 | 10.10.0.194, TCP 445 | Authenticated corporate shared files |
| Nginx | SRV2 | 10.10.0.195, TCP 80/443 | Internal Engineering website; HTTP redirects to HTTPS |
| OpenSSH | SRV2 | 10.10.0.195, TCP 22 | Restricted SFTP access |

### SRV1

- Kea listens on UDP sockets because initial DHCP requests arrive through DSW1's relay. Five pools serve the client VLANs; the Servers VLAN uses static addressing.
- BIND is authoritative for `campus.test` and `0.10.10.in-addr.arpa`. It provides recursion and forwards external queries to `8.8.8.8`; guest queries are excluded.
- Samba provides the authenticated read/write `shared` share, using SMB2 or newer and the lab account `campususer`.

### SRV2

- Nginx hosts the internal Engineering page at `https://srv2.campus.test`. HTTP redirects to HTTPS.
- TLS supports TLS 1.2 and TLS 1.3. The self-signed lab certificate is explicitly trusted by the test client when verifying HTTPS.
- OpenSSH provides SFTP for the `engineering` user. The account is confined to a chroot with a writable `/files` directory, without interactive shell access or forwarding.

See the [deployment guide](deployment-guide.md) for image builds, persistent storage, service startup and test commands.

## 5. Segmentation

Extended IPv4 ACLs are applied inbound on each DSW1 VLAN SVI. Rules allow the required services, relevant return traffic and each subnet's own gateway ping; other internal traffic from restricted VLANs is denied. Corporate and guest clients have WAN connectivity, while server-originated WAN traffic is limited to SRV1's public DNS forwarder.

IT has broad outbound connectivity, subject to compatible return rules on the destination VLAN and service-level authentication. Guests can obtain and renew DHCP leases and use public DNS but cannot use corporate services.

The [security policy](security-policy.md) describes the exact exceptions and limitations.

## 6. Scope and limitations

- R1, DSW1 and SRV1 are single points of failure; high availability is not implemented.
- The private /24 is sized for the project rather than extensive future growth.
- Guest wireless and actual production-scale physical access ports are abstracted.
- The lab does not include a stateful firewall, enterprise identity management, comprehensive management-plane hardening or centralized monitoring.
- Routed SVI ACLs cannot isolate same-VLAN traffic; a separate mechanism would be needed for that.
- PAT provides address translation, not a complete firewall policy.
- GNS3 images, the virtual NAT network and the host environment may behave differently from physical equipment.
- Docker startup scripts intentionally keep the service environment simple; service updates, automated restart supervision and orchestration are outside this project's scope.

## 7. Configuration references

- [Network device configurations](../config/network/)
- [SRV1 configurations](../config/SRV1/)
- [SRV2 configurations](../config/SRV2/)
- [Dockerfiles](../docker/)
- [Validation results](validation-results.md)
