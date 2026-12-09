# Security Policy

## Intended connection-initiation matrix
A = allow; L = limited services; D = deny; — = same VLAN, outside routed ACL scope. This is a policy objective, not a claim of stateful enforcement.

| Source | Sales | Engineering | Admin | SRV1 | SRV2 | IT/Mgmt | External |
|---|---|---|---|---|---|---|---|
| Sales | — | D | D | L | D | D | A |
| Engineering | D | — | D | L | L | D | A |
| Admin | D | D | — | L | D | D | A |
| IT/Mgmt | A | A | A | A | A | — | A |
| Guest | D | D | D | L* | D | D | A |

*Guest exception: DHCP only as needed, including direct unicast renewal; no DNS, SMB or SSH access to SRV1. Initial DHCP uses relay. Guest DNS uses public resolvers.

## Service policy

| Destination | Service | Transport | Authorized sources |
|---|---|---|---|
| SRV1 | SMB | TCP 445 | Employee departments, IT |
| SRV1 | DNS | UDP/TCP 53 | Employee departments, IT |
| SRV1 | DHCP | UDP 67/68 | Relay and authorized client renewal traffic |
| SRV1 | SSH | TCP 22 | IT |
| SRV2 | HTTP | TCP 80 | Engineering, IT |
| SRV2 | HTTPS | TCP 443 | Engineering, IT |
| SRV2 | SSH/SFTP | TCP 22 | Engineering, IT |

IT has broad network access under the matrix; listed services are expected services, not an exhaustive IT allowlist. Device management SSH restricted to IT; apply management-plane restrictions on devices as well as routed ACLs. No unsolicited external access to internal services is intended. No inbound NAT mappings.

## Enforcement considerations
DSW SVI ACLs are the planned segmentation mechanism. Account for DHCP broadcasts, relay and renewal, DNS over both transports, and legitimate return traffic. Ordinary IOS ACLs are stateless; TCP established matching is not full state tracking and UDP/ICMP responses require deliberate treatment. Do not silently claim strict directional isolation if the implementation cannot provide it. Same-VLAN traffic (including between servers and between IT hosts and management interfaces) bypasses routed ACLs; host permissions/firewalls and device management controls are relevant. Server-initiated traffic policy has not been fully specified; define required DNS upstream, updates and administrative traffic during implementation. Test and document any exceptions.
