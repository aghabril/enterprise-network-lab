# Enterprise Network Lab

A practical post-CCNA project implementing and troubleshooting a small enterprise campus network in GNS3. The lab combines Cisco routing and switching, Linux network services, VLAN access control and Python-based testing.

## Project at a glance

- **Network:** Six VLANs, VLSM, 802.1Q trunks, inter-VLAN routing, static routes and PAT.
- **Security:** Service-specific extended ACLs, Guest isolation and restricted server traffic.
- **Services:** Centralized Kea DHCP with relay, BIND9 DNS, Samba file sharing, Nginx HTTPS and chrooted SFTP on two Ubuntu Docker servers.
- **Validation:** A relocatable Linux test client, Python verification script and Wireshark packet captures.

The recorded regression runs across all six VLANs produced **108/108 expected results** (90 reachability checks and 18 DNS checks). Application services were also tested manually. The script uses fixed test addresses, which must be checked against current DHCP assignments before each run.

[Validation results](docs/validation-results.md) · [Regression logs](results/final-regression/) · [Python script](scripts/verification_tests.py)

## Troubleshooting highlights

Several investigations went beyond initial device configuration and required examining packet behavior, routing decisions or Linux service state.

| Problem | Investigation and resolution |
|---|---|
| Access switches unreachable from other VLANs | Wireshark showed ARP requests for an off-subnet destination instead of its gateway. Enabled IP routing and added a static default route to resolve the observed IOL behavior. |
| Routing loop | Identified a potential loop between the edge router's summary route and the distribution switch's default route. Captured the decreasing TTL during a controlled test; a Null0 discard route prevented the loop. |
| Nginx running without listening sockets | Used the process list and socket inspection to narrow the issue to service configuration. Recreated a missing site-enabling symbolic link and added the fix to the startup script. |
| Intermittent DHCP startup failure | Compared the Kea PID file against running processes, identified stale state and updated the startup script to handle it safely. |
| SFTP files inaccessible | Traced the problem to missing directory traversal permissions while maintaining a root-owned chroot and separate writable directory. |

[Full troubleshooting investigations and lessons learned](docs/troubleshooting.md)

**Selected packet evidence:** [Routing loop and Null0](captures/routing/routing-loop.png) · [DHCP relay](captures/dhcp/dhcp-engineering-server.png) · [Engineering HTTPS permitted](captures/acl/engineering-acl-permitted-https.png) · [Sales HTTPS denied](captures/acl/sales-acl-denied-https.png)

## Topology

![Logical network topology](diagrams/logical-topology.png)

The distribution switch provides VLAN gateways, DHCP relay and ACL enforcement. Three access switches connect departmental endpoints; the edge router provides WAN connectivity.

[View the implemented GNS3 topology](diagrams/gns3-enterprise-network-lab.png)

## Explore the project

| Area | Resources |
|---|---|
| Network design | [Architecture](docs/network-design.md), [addressing plan](docs/addressing-plan.md), [security policy](docs/security-policy.md) |
| Implementation | [Cisco and Linux configurations](config/), [Dockerfiles](docker/) |
| Verification | [Validation plan](docs/validation-plan.md), [packet captures](captures/) |

## Run the lab

[Portable GNS3 project](gns3/enterprise-network-lab-v1.0.gns3project) · [Deployment guide](docs/deployment-guide.md)

Compatible Cisco images are required and are not included. The export was tested in the existing GNS3 environment, not on a fresh host.

This is an isolated learning lab, not a production design. It uses single-path routing and stateless ACLs; same-VLAN traffic bypasses routed ACLs. The export intentionally retains lab-only credentials and keys for reproduction.
