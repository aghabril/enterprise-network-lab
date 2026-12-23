# Validation Results

## 1. Final regression summary

Following a full lab restart, the verification script was run from the relocatable Linux client in each of the six VLANs.

| VLAN | ICMP/hostname reachability | DNS | Total passed | Failed | Raw test output |
|---|---:|---:|---:|---:|---|
| 101 Sales | 15/15 | 3/3 | 18 | 0 | [Sales](../results/final-regression/vlan101-sales.txt) |
| 102 Engineering | 15/15 | 3/3 | 18 | 0 | [Engineering](../results/final-regression/vlan102-engineering.txt) |
| 103 Administration | 15/15 | 3/3 | 18 | 0 | [Administration](../results/final-regression/vlan103-administration.txt) |
| 110 Servers | 15/15 | 3/3 | 18 | 0 | [Servers](../results/final-regression/vlan110-servers.txt) |
| 120 IT/Management | 15/15 | 3/3 | 18 | 0 | [IT](../results/final-regression/vlan120-it.txt) |
| 130 Guest | 15/15 | 3/3 | 18 | 0 | [Guest](../results/final-regression/vlan130-guest.txt) |
| **Total** | **90/90** | **18/18** | **108/108** | **0** | |

A pass means the actual result matched the expected result, including a failed connection where access was intentionally denied. The 108 results count only automated ping and DNS checks, not interactive service tests or every item in the validation plan.

The user-developed [Python verification script](../scripts/verification_tests.py) runs ping and dig using subprocess calls, applies timeouts, checks DNS answers for valid IPv4 addresses, and compares results against a VLAN-specific policy. The script also runs separate interactive SFTP and SMB tests and a curl HTTP request.

## 2. Reachability results

The script tests representative gateway and host addresses, both server addresses, an external IP and an external hostname. The following table condenses the saved results by destination group.

**Yes** = expected and observed reachability; **No** = expected and observed lack of reachability.

| Source VLAN | Engineering gateway/host | Sales gateway/host | Admin gateway/host | Server gateway/SRV1/SRV2 | IT gateway/host | Guest gateway/host | External IP/name |
|---|---|---|---|---|---|---|---|
| Sales | No | Yes | No | No | No | No | Yes |
| Engineering | Yes | No | No | No | No | No | Yes |
| Administration | No | No | Yes | No | No | No | Yes |
| Servers | No | No | No | Yes | No | No | No |
| IT/Management | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| Guest | No | No | No | No | No | Yes | Yes |

A server ping denial from a corporate VLAN does not mean authorized TCP or UDP services are unavailable. The ACL intentionally permits specific application protocols without permitting arbitrary ICMP echo requests to the servers.

## 3. DNS results

| Source VLAN | Internal A record via SRV1 | External A record via SRV1 | External A record via 8.8.8.8 |
|---|---|---|---|
| Sales | Success | Success | Success |
| Engineering | Success | Success | Success |
| Administration | Success | Success | Success |
| Servers | Success | Success | Denied |
| IT/Management | Success | Success | Success |
| Guest | Denied | Denied | Success |

Internal DNS verification requests `srv2.campus.test` from `10.10.0.194` and expects `10.10.0.195`. External checks request `google.com` and expect a valid IPv4 answer rather than a fixed address.

The Servers row represents the ordinary verification client with a temporary static address in that VLAN. SRV1 itself is specifically permitted to reach 8.8.8.8 on DNS ports.

Reverse lookups and TCP DNS were also checked separately during implementation. They are not included in the final automated count.

## 4. Application-level regression results

The saved script output includes interactive service checks. These are assessed separately from the automated 108 checks.

| Source VLAN | SMB to SRV1 | HTTP to SRV2 | SFTP to SRV2 |
|---|---|---|---|
| Sales | Authenticated; share listed | Connection blocked | Connection blocked |
| Engineering | Authenticated; share listed | HTTP 301 | Authenticated; files listed |
| Administration | Authenticated; share listed | Connection blocked | Connection blocked |
| Servers | Authenticated; share listed | HTTP 301 | Authenticated; files listed |
| IT/Management | Authenticated; share listed | HTTP 301 | Authenticated; files listed |
| Guest | Connection blocked | Connection blocked | Name resolution failed* |

\* The guest SFTP command used the internal hostname, so failure to resolve it prevented a TCP 22 connection attempt. The ACL denies direct access to SRV2 as configured; the guest SFTP transcript by itself does not independently prove a port-level deny.

The curl command in the final regression requests HTTP by IP address and does not follow the redirect. HTTP 301 therefore verifies the HTTP listener and redirect, not a completed HTTPS session. HTTPS access, explicit certificate trust, denied Sales HTTPS and TLS packet behavior were tested separately.

The server-VLAN client can reach both servers at Layer 2; its access is not subject to DSW1's routed server ACL for same-subnet traffic.

## 5. Packet capture evidence

Each scenario includes a Wireshark capture and a screenshot for quick review. Full captures are available for examining the relevant headers and packet exchanges.

### Routing loop and Null0

[Capture](../captures/routing/routing-loop.pcapng) | [Screenshot](../captures/routing/routing-loop.png)

The 1,300-frame capture includes three consecutive phases:

| Frame range | State | Observation |
|---|---|---|
| 1–10 | Null0 installed | Five echo requests to 10.10.0.241 and five destination-unreachable responses; loop prevented. |
| 11–1290 | Null0 temporarily removed | Packets circulate between R1 and DSW1; TTL decreases until ICMP time exceeded is generated. |
| 1291–1300 | Null0 restored | Destination-unreachable responses return; loop prevented again. |

The intermediate phase contains 1,275 forwarded echo-request frames and five ICMP time-exceeded responses. The capture demonstrates how static summary and default routes can form a loop when the destination belongs to unallocated address space, and why a discard route is useful.

### PAT

[Inside capture](../captures/pat/pat-inside.pcapng) | [Inside screenshot](../captures/pat/pat-inside.png)  
[Outside capture](../captures/pat/pat-outside.pcapng) | [Outside screenshot](../captures/pat/pat-outside.png)

The inside capture shows traffic from Engineering (10.10.0.6) and Sales (10.10.0.134) toward 8.8.8.8. The outside capture shows the translated source address, 192.168.122.118, which was R1's DHCP-assigned outside address at the time. The destination remains unchanged; the TTL decreases across R1. ICMP identifiers allow PAT to distinguish the flows (for example, Engineering's observed identifier 18750 becomes 1025 on the outside).

### Relayed DHCP

[Client capture](../captures/dhcp/dhcp-engineering-client.pcapng) | [Client screenshot](../captures/dhcp/dhcp-engineering-client.png)  
[Server capture](../captures/dhcp/dhcp-engineering-server.pcapng) | [Server screenshot](../captures/dhcp/dhcp-engineering-server.png)

The four-packet DHCP exchanges show the initial client broadcast and the relayed unicast request to SRV1. The relay agent address changes from 0.0.0.0 to 10.10.0.1, identifying Engineering's subnet. The client MAC and transaction ID identify the exchange; the offer contains the assigned address, router, DNS and lease parameters.

### HTTP and HTTPS

[Capture](../captures/tls/http-https-comparison.pcapng) | [Screenshot](../captures/tls/http-https-comparison.png)

This comparison was captured before HTTP redirection was configured. Plain HTTP exposes the request and response contents. HTTPS shows the TCP/TLS handshake and encrypted application data, including visible transport ports and the observed TLS 1.3 negotiation. Encrypted content is not readable without the necessary TLS secrets.

### ACL: Engineering HTTPS permitted

[Capture](../captures/acl/engineering-acl-permitted-https.pcapng) | [Screenshot](../captures/acl/engineering-acl-permitted-https.png)

The Engineering client initiates a connection to SRV2 TCP 443. Frames 14–16 show a successful TCP handshake, followed by TLS Client Hello and further TLS traffic. This demonstrates the permitted connection.

### ACL: Sales HTTPS denied

[Capture](../captures/acl/sales-acl-denied-https.pcapng) | [Screenshot](../captures/acl/sales-acl-denied-https.png)

Frame 7 shows a TCP SYN from 10.10.0.135 toward 10.10.0.195:443. Frame 8 shows DSW1 (10.10.0.129) returning ICMP destination unreachable, type 3 code 13 (administratively prohibited). The ICMP payload includes part of the rejected original packet, explaining why a Wireshark filter matching the original TCP connection can also match the ICMP response. The exchange demonstrates the policy deny independently of the final script's HTTP test.

### ACL: Guest DHCP permitted

[Capture](../captures/acl/guest-acl-dhcp.pcapng) | [Screenshot](../captures/acl/guest-acl-dhcp.png)

The Guest client obtains a valid DHCP lease despite the general deny of internal destinations. This demonstrates that DHCP exceptions are placed before the internal deny.

## 6. Manual validation and restart checks

The following work was performed during implementation or final testing. Unlike the final regression logs and the packet captures, not every manual check has an individual saved transcript.

| Area | Observations |
|---|---|
| VLANs, trunks and routing | Same-VLAN forwarding, routed gateways, management reachability and static routes verified with IOS show commands and pings. |
| DHCP | All configured pools functioned; lease options, relay, abbreviated T1/T2 renewal testing and lease persistence checked. |
| DNS | Internal and external forward queries, PTR queries and TCP DNS checked. |
| SMB | Authenticated access, protected share, file operations and persistence checked; anonymous share access denied. |
| HTTPS | Confirmed web page retrieval, TLS inspection, untrusted self-signed certificate rejection and successful explicit trust. |
| SFTP | Valid and invalid authentication, file access, chroot, writable directory and restricted shell behavior checked. |
| ACL | Employee, Guest, IT and server policy checked; temporary SSH service in Engineering used to validate IT SSH reply allowance. |
| Startup scripts | Runtime directories, detached startup, account reconstruction, config validation and cleanup tested. |
| Persistence | Server configuration, DHCP leases, shared test files and SFTP files survived restart. |
| Export/import | Original and cleaned portable exports imported locally using the existing GNS3 VM/images. Engineering verification passed; Guest isolation and IT reachability sampled. |

After resolving the intermittent SRV1 startup problem, SRV1 was stopped and started independently three times and the full topology was restarted several times. Services started successfully and the Engineering verification script passed. See [troubleshooting](troubleshooting.md).

## 7. Coverage and further improvements

The final automated tests establish the expected reachability and DNS outcomes for the selected addresses. They do not constitute exhaustive stateful firewall testing or a production security audit. A timeout or lack of a DNS answer cannot distinguish every underlying cause of failure.

The manual test evidence is reported separately; no claim is made that all 72 retrospectively listed test cases have independently archived results. The portable export was verified in the existing working environment, not on a completely fresh machine.

Potential next steps include automating service-specific TCP connections or application-level checks (e.g., Python sockets, HTTP response and certificate validation, authenticated file operations), automatically selecting or validating VLAN source addressing and producing machine-readable test reports.

See the [validation plan](validation-plan.md) for expected results and the [security policy](security-policy.md) for enforcement limitations.
