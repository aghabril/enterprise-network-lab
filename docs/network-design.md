# P1 — Small Enterprise Network Design

**Status:** P1.2 design baseline; implementation and validation pending.

## Objectives
Design and implement a segmented small-office network in GNS3 using Cisco IOL/IOL-L2, centralized Linux services, OSPF, DHCP relay, ACLs and PAT. Demonstrate practical configuration and troubleshooting skills.

## Business requirements
Sales (20 devices), Engineering (40), Administration (15), Servers (8), IT/Management (8 including infrastructure), Guest (40). Employee departments use shared file storage; Engineering additionally uses a development server. IT administers infrastructure. Guests require external connectivity only, except necessary DHCP traffic.

## Topology
Two-tier collapsed-core design. R1 is the WAN edge; DSW performs inter-VLAN routing. Three L2 access switches connect directly to DSW. ASW1 serves Sales and Administration; ASW2 serves Servers, IT and Guest; ASW3 serves Engineering. No inter-access-switch links.

```mermaid
graph TD
 ISP[Simulated ISP] --- R1
 R1 ---|Routed /30| DSW
 DSW ---|802.1Q| ASW1
 DSW ---|802.1Q| ASW2
 DSW ---|802.1Q| ASW3
 ASW1 --- Sales
 ASW1 --- Administration
 ASW2 --- SRV1
 ASW2 --- SRV2
 ASW2 --- IT
 ASW2 --- Guest
 ASW3 --- Engineering
```

| Trunk | Required VLANs |
|---|---|
| DSW–ASW1 | 101, 103, 120 |
| DSW–ASW2 | 110, 120, 130 |
| DSW–ASW3 | 102, 120 |

VLAN 120 is carried on every trunk for switch management. DSW hosts all six gateway SVIs. R1–DSW is a routed link, not a trunk. Access switches use static management SVIs and DSW as their management default gateway.

## Network services
SRV1 (10.10.0.194): DHCP, DNS, SMB file sharing, SSH administration. SRV2 (10.10.0.195): development web application (HTTP/HTTPS), SSH and SFTP. Linux servers are planned; Debian, Kea, BIND9, Samba, Nginx and OpenSSH are proposed software, not yet verified in GNS3. Developers receive appropriate account/file permissions, not automatic administrative privileges.

DHCP relay on the five client VLAN SVIs points to SRV1. Servers use static addressing. Employee and IT clients receive internal DNS; guests receive public DNS (specific resolver pending). See addressing plan.

## Routing and WAN
OSPF area 0 between R1 and DSW only. All six DSW SVIs are passive and their individual prefixes are advertised. R1 originates a default route conditionally when its own default route exists. ISP-facing interface is outside OSPF. Static routing would suffice; OSPF is selected for practice and expandability. No intra-area summarization is planned.

R1 uses a static default route via 203.0.113.1. WAN address 203.0.113.2/30; documentation-only subnet represents a simulated ISP, not real Internet connectivity. PAT overload uses R1 WAN address; DSW-facing interface is inside, ISP-facing interface outside. Source eligibility 10.10.0.0/24. No static NAT, port forwarding or public services. NAT eligibility is distinct from security authorization.

## Simulation scope and limitations
Representative endpoints: two each in Sales, Engineering, Administration and Guest; one IT workstation; two servers (11 endpoints). Production port sizing is not fully engineered; guest wireless is abstracted. DSW, R1 and SRV1 are single points of failure. IT workstations share the management VLAN with switches, so routed ACLs cannot isolate same-VLAN traffic. /24 allocation limits expansion. Conditional OSPF default withdrawal does not detect all upstream outages. PAT is not a substitute for a firewall. Stateless ACLs cannot fully enforce arbitrary connection-initiation policies.

## Pending implementation decisions
Choose Linux appliance and verify image features, actual interface numbering, native VLAN handling, external test host/ISP simulation, public DNS resolver and reachability, internal DNS names, HTTPS certificate approach, device credentials and management controls. Confirm ACL feasibility and document deviations from intended policy. Preserve original draw.io topology separately and update it to match implementation.
