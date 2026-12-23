# Security Policy

## 1. Connectivity objectives

The campus uses routed VLAN segmentation to permit required business services while restricting unnecessary internal communication.

**A** = broad outbound access; **L** = limited to specified services; **D** = denied for ordinary connection initiation; **—** = same VLAN, outside routed ACL scope.

| Source | Sales | Engineering | Admin | SRV1 | SRV2 | IT/Mgmt | Guest | External |
|---|---|---|---|---|---|---|---|---|
| Sales | — | D | D | L | D | D | D | A |
| Engineering | D | — | D | L | L | D | D | A |
| Administration | D | D | — | L | D | D | D | A |
| IT/Management | A | A | A | A | A | — | A | A |
| Guest | D | D | D | L* | D | D | — | A |

\* Guest access to SRV1 is restricted to DHCP, including direct DHCP renewal. Guests use public DNS and have no access to the internal DNS or shared files.

The matrix summarizes connection-initiation objectives, not all individual packet permits. In particular, all client VLANs can ping their own gateway, and they may return permitted diagnostic traffic to IT. IT's outbound ACL is broad, but destination-side return ACLs and application authentication still apply. Access to devices within the same VLAN is not restricted by these routed ACLs.

## 2. Authorized services

| Destination | Service | Protocol / port | Authorized sources |
|---|---|---|---|
| SRV1 | DHCP | UDP 67/68 | Relay and client renewal traffic, including Guest |
| SRV1 | DNS | UDP and TCP 53 | Sales, Engineering, Administration, IT; local server VLAN |
| SRV1 | SMB | TCP 445 | Sales, Engineering, Administration, IT; local server VLAN |
| SRV2 | HTTP | TCP 80 | Engineering, IT; local server VLAN |
| SRV2 | HTTPS | TCP 443 | Engineering, IT; local server VLAN |
| SRV2 | SFTP | TCP 22 | Engineering, IT; local server VLAN |
| Public DNS (8.8.8.8) | DNS | UDP and TCP 53 | SRV1 and WAN-enabled client VLANs |
| WAN | IP traffic | IP | Sales, Engineering, Administration, IT, Guest |

The SFTP and SMB services require valid lab credentials. Network reachability does not bypass application authentication. SRV1 does not provide an SSH administration service in the implemented design.

## 3. ACL placement

Named extended ACLs are applied inbound on the VLAN SVIs of DSW1.

| VLAN | ACL | Direction |
|---|---|---|
| 101 Sales | `sales-acl` | Inbound |
| 102 Engineering | `engineering-acl` | Inbound |
| 103 Administration | `admin-acl` | Inbound |
| 110 Servers | `servers-acl` | Inbound |
| 120 IT/Management | `it-acl` | Inbound |
| 130 Guest | `guest-acl` | Inbound |

Filtering traffic as it enters the distribution switch provides a centralized implementation close to the routed source.

### Employee VLANs

The Sales, Engineering and Administration ACLs share a common structure:

1. Permit initial DHCP broadcasts (0.0.0.0, UDP 68 to 255.255.255.255, UDP 67).
2. Permit broadcasts from the allocated source subnet for DHCP rebinding.
3. Permit unicast DHCP renewal to SRV1 (UDP 68 to 67).
4. Permit both UDP and TCP DNS and TCP 445 SMB access to SRV1.
5. For Engineering only, permit TCP 80, 443 and 22 to SRV2.
6. Permit TCP source port 22 with `established` toward IT, and ICMP echo replies to IT.
7. Permit ICMP echo requests to the VLAN's own gateway.
8. Deny other IP traffic destined to the internal campus /24.
9. Permit other traffic from the VLAN's source subnet for WAN access.

The final implicit deny rejects unmatched traffic. The ordering of exceptions before the internal deny is essential.

### Guest VLAN

Guests are permitted initial DHCP broadcasts, rebinding broadcasts and direct DHCP renewal to SRV1. Guest hosts can ping their own gateway and reply to IT echo requests. Remaining traffic to `10.10.0.0/24` is denied, and traffic to external destinations is permitted from the guest subnet.

Guests are not provided with SSH return exceptions or access to internal DNS, SMB, web or SFTP services. Public DNS is supplied via DHCP.

### IT/Management VLAN

The IT ACL permits initial DHCP broadcasts and all IP traffic sourced from `10.10.0.208/28`. The IT VLAN is the trusted diagnostic segment in this lab. The other VLANs' rules permit ICMP echo replies and selected service responses, not arbitrary replies to every possible IT-initiated connection.

For employee SSH diagnostics, the TCP source port 22 established rule permits replies from a listening SSH server. This was tested with a temporary SSH server in Engineering rather than installing an SSH server on every VLAN.

## 4. Server VLAN policy

The servers ACL is intentionally more restrictive than the client ACLs. Only required service responses, DNS forwarding and basic diagnostics are permitted to leave the Server VLAN.

| Source | Destination | Permit |
|---|---|---|
| SRV1 UDP 67 | Internal /24 UDP 67 | DHCP relay responses |
| SRV1 UDP 67 | Internal /24 UDP 68 | Direct DHCP responses |
| Server subnet | Guest subnet | Deny all remaining traffic (before DNS/SMB return permits) |
| SRV1 UDP 53 | Internal /24 | DNS responses, except Guest |
| SRV1 TCP 53, 445 | Internal /24 | Established DNS/SMB responses, except Guest |
| SRV1 | 8.8.8.8 | UDP/TCP destination port 53 |
| SRV2 TCP 22, 80, 443 | Engineering and IT | Established service responses |
| Server subnet | Own gateway | ICMP echo |
| Server subnet | IT | ICMP echo-reply |
| All other routed server traffic | Any | Implicit deny |

The DHCP rules identify SRV1 specifically and allow both relay responses (UDP 67 to 67) and direct client responses (67 to 68). They must precede the Guest deny so the server can respond to guest DHCP requests.

SRV2 has no general WAN allowance. SRV1's external access is limited to public DNS. The Docker images are built or updated outside the restricted server VLAN; in a production environment, an approved update path would be necessary.

## 5. Application-level restrictions

- **BIND:** The `no-guest` ACL excludes the guest subnet before allowing the campus /24 and loopback. Both recursive and ordinary DNS queries are limited by this ACL.
- **Samba:** SMB2 or newer, TCP 445, authenticated-only share, guest mapping disabled, `valid users = campususer`. Unix password synchronization is disabled. File ownership and permissions are managed on the server.
- **Nginx:** HTTP redirects to HTTPS. TLS 1.2 and TLS 1.3 are enabled, with a self-signed certificate for the lab.
- **OpenSSH:** Root login and empty passwords are disabled. Only the `engineering` account is allowed; `ForceCommand internal-sftp`, chroot, disabled forwarding and disabled TTY restrict access to file transfers.

The credentials, private keys and password data retained in the portable lab are deliberately for isolated testing only and must not be reused in real environments.

## 6. Security limitations

- IOS extended ACLs are stateless. The TCP `established` keyword checks ACK or RST flags; it does not track a connection or prove that a packet is a genuine response.
- Matching a UDP source port does not prove that a response corresponds to an existing request. The server ACL provides limited directional filtering rather than stateful session inspection.
- Same-VLAN traffic bypasses SVI ACLs, including SRV1-to-SRV2 traffic and IT hosts communicating with switch management interfaces. Host-based controls or additional segmentation would be needed.
- Source-subnet matching provides basic restrictions, not full anti-spoofing within a VLAN.
- Application-level actions (for example HTTP GET versus POST) cannot be distinguished by these port-based ACLs; HTTPS also encrypts application contents.
- No comprehensive device management-plane SSH/AAA policy or stateful perimeter firewall is implemented. PAT is not a replacement for a firewall and no inbound service mappings are configured.

## 7. Evidence

- [DSW1 ACL configuration](../config/network/DSW1.cfg)
- [Engineering permitted HTTPS capture](../captures/acl/engineering-acl-permitted-https.pcapng) — [screenshot](../captures/acl/engineering-acl-permitted-https.png)
- [Sales denied HTTPS capture](../captures/acl/sales-acl-denied-https.pcapng) — [screenshot](../captures/acl/sales-acl-denied-https.png)
- [Guest DHCP capture](../captures/acl/guest-acl-dhcp.pcapng) — [screenshot](../captures/acl/guest-acl-dhcp.png)
- [Validation plan](validation-plan.md) and [results](validation-results.md)
