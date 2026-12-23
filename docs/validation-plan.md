# Validation Plan

## 1. Approach

Validation combines device configuration inspection, endpoint tests, application-level tests, packet analysis and restart/import checks. Test both permitted and prohibited traffic: a successful connection alone does not establish that segmentation works.

The following test identifiers provide a retrospective structure for the work performed during implementation and final regression testing. They describe the expected outcome, not a claim that every row has a separately saved test artifact. See [validation results](validation-results.md) for recorded evidence and coverage limitations.

## 2. Network infrastructure

| ID | Test | Expected result |
|---|---|---|
| T01 | VLAN membership (`show vlan brief`) | Access ports belong to the correct VLANs. |
| T02 | Trunks (`show interfaces trunk`) | Only required VLANs, including management, are carried. |
| T03 | Same-VLAN connectivity | Assigned hosts can ping within their VLAN. |
| T04 | Interface addressing (`show ip interface brief`) | Six SVIs, management interfaces and transit /30 match the addressing plan. |
| T05 | Routing tables (`show ip route`) | R1 summary, DSW1 default and Null0 routes, access-switch default routes and connected subnets are correct. |
| T06 | Management reachability | IT can ping the management SVIs; access switches can reach their gateway and authorized remote addresses. |
| T07 | Unallocated campus addresses | Null0 discards traffic for unused addresses; temporary controlled removal demonstrates the loop. |
| T08 | WAN DHCP | R1 obtains an upstream IP address and default route and can reach an external IP. |
| T09 | PAT | WAN-enabled clients can reach an external IP; inside/outside translation is visible on R1 and in captures. |

## 3. DHCP

| ID | Test | Expected result |
|---|---|---|
| T10 | Initial DHCP acquisition | All five DHCP-enabled VLANs receive appropriate addresses. |
| T11 | DHCP options | Mask, gateway, DNS and lease duration match the addressing plan. No DHCP pool exists for Servers. |
| T12 | DHCP relay | DSW1 relays initial requests to SRV1; giaddr identifies the originating subnet. |
| T13 | T1 unicast renewal | A client with an existing lease can renew directly with SRV1. |
| T14 | T2 broadcast rebinding | When T1 is blocked in a controlled test, a broadcast rebinding request can pass the ACL and be relayed. Restore the original ACL and lease durations afterward. |
| T15 | Lease persistence | Kea's leases remain available following a service/container restart. |
| T16 | Guest DHCP | Guests receive guest addresses and public DNS, despite internal service restrictions. |

## 4. DNS

| ID | Test | Expected result |
|---|---|---|
| T17 | Internal forward lookup | SRV1 resolves internal A records, e.g. srv2.campus.test to 10.10.0.195. |
| T18 | Internal reverse lookup | PTR records resolve static infrastructure addresses back to their names. |
| T19 | External recursion/forwarding | Authorized clients resolve external names through SRV1. |
| T20 | TCP DNS | Authorized clients can use `dig +tcp` as well as normal UDP queries. |
| T21 | Guest DNS | Direct public DNS queries succeed; internal SRV1 queries fail. |
| T22 | Server DNS | SRV1 forwards to 8.8.8.8; server-VLAN clients resolve through SRV1 but cannot use public DNS directly unless explicitly authorized. |

## 5. Shared file service (SMB)

| ID | Test | Expected result |
|---|---|---|
| T23 | Valid SMB login | Authenticated user can access the shared directory. |
| T24 | Invalid SMB login | Incorrect credentials are rejected. |
| T25 | Anonymous access | Anonymous clients cannot connect to the protected share. |
| T26 | File operations | Authorized user can list and transfer files in the shared directory. |
| T27 | Guest SMB | Guest VLAN cannot connect to TCP 445 on SRV1. |

## 6. Web and TLS

| ID | Test | Expected result |
|---|---|---|
| T28 | HTTP redirect | TCP 80 returns an HTTP redirect to the HTTPS hostname. |
| T29 | HTTPS access | Authorized client retrieves the Engineering page over TLS. |
| T30 | Explicit certificate trust | `curl --cacert srv2.crt https://srv2.campus.test` succeeds. |
| T31 | Untrusted certificate | A client without trust in the lab certificate rejects it by default. |
| T32 | Unauthorized web access | Sales, Administration and Guest cannot access SRV2's web ports. |
| T33 | HTTP versus HTTPS | Wireshark shows readable application content in plaintext HTTP but not encrypted HTTPS. |

## 7. SFTP

| ID | Test | Expected result |
|---|---|---|
| T34 | Valid SFTP login | The engineering lab account can authenticate and list files. |
| T35 | Invalid SFTP login | Incorrect credentials are rejected. |
| T36 | File operations | An authorized user can upload/download files in the writable directory. |
| T37 | Chroot | The account cannot navigate above its assigned root. |
| T38 | Chroot root permissions | User cannot write to the chroot root; writes are permitted in /files. |
| T39 | Interactive SSH restrictions | Engineering cannot obtain an interactive shell; root SSH login is disabled. |
| T40 | Unauthorized SFTP access | Sales, Administration and Guest lack routed TCP 22 access to SRV2. |

## 8. ACL and segregation tests

| ID | Test | Expected result |
|---|---|---|
| T41 | Corporate departmental isolation | Unauthorized interdepartment IP traffic is blocked. |
| T42 | Corporate shared services | Sales, Engineering and Administration can use SRV1 DNS and SMB. |
| T43 | Engineering service access | Engineering can access SRV2 HTTP/HTTPS and SFTP. |
| T44 | Guest isolation | Guest can use DHCP, own gateway and Internet but not other routed internal services. |
| T45 | IT diagnostics | IT can ping representative hosts and gateways in all VLANs. |
| T46 | IT SSH return traffic | IT can connect to a temporary Engineering SSH server; permitted established responses return. |
| T47 | Unauthorized SSH initiation | A connection to that test server from the Servers VLAN is blocked. |
| T48 | Server service replies | Authorized DHCP, DNS, SMB, HTTP(S) and SFTP exchanges succeed under the servers ACL. |
| T49 | Server-initiated traffic restriction | General server WAN and unauthorized routed LAN traffic fail; specified SRV1 DNS forwarding works. |
| T50 | Own gateway ping | Hosts can ping their own VLAN gateway. |
| T51 | External access | WAN-enabled VLANs can reach an external IP and hostname; ordinary server-VLAN clients cannot. |

## 9. Persistence and lifecycle

| ID | Test | Expected result |
|---|---|---|
| T52 | SRV1 startup | DHCP, DNS and Samba start automatically. |
| T53 | SRV2 startup | Nginx and sshd start automatically. |
| T54 | Console Ctrl+C | Interrupting a foreground console command does not terminate the detached service script. |
| T55 | Account persistence | Stable UID/GID and persistent credential data restore functional SMB and SFTP accounts. |
| T56 | Configuration persistence | Service configuration is retained; Nginx site symlink is recreated at startup. |
| T57 | File persistence | Shared and SFTP test files remain accessible after restart. |
| T58 | Full restart regression | All devices restart and expected VLAN connectivity and services remain functional. |
| T59 | Repeat SRV1 restart | Guard against a stale Kea PID file; repeated starts should succeed without duplicate Kea instances. |

## 10. Packet capture evidence

| ID | Test | Evidence |
|---|---|---|
| T60 | Routing loop prevention | [Routing loop](../captures/routing/routing-loop.pcapng) |
| T61 | PAT before/after translation | [Inside](../captures/pat/pat-inside.pcapng), [outside](../captures/pat/pat-outside.pcapng) |
| T62 | Client-side DHCP | [Engineering client](../captures/dhcp/dhcp-engineering-client.pcapng) |
| T63 | Server-side relayed DHCP | [Engineering server](../captures/dhcp/dhcp-engineering-server.pcapng) |
| T64 | HTTP/TLS comparison | [HTTP versus HTTPS](../captures/tls/http-https-comparison.pcapng) |
| T65 | Engineering permitted HTTPS | [Permitted traffic](../captures/acl/engineering-acl-permitted-https.pcapng) |
| T66 | Sales denied HTTPS | [Denied traffic](../captures/acl/sales-acl-denied-https.pcapng) |
| T67 | Guest DHCP exception | [Guest DHCP](../captures/acl/guest-acl-dhcp.pcapng) |

## 11. Export and portability

| ID | Test | Expected result |
|---|---|---|
| T68 | Portable export | GNS3 project is exported without snapshots or redistributed Cisco images. |
| T69 | Import | Portable project imports into a new local project using the installed GNS3 VM and compatible images. |
| T70 | Imported service startup | Servers automatically start, clients obtain addresses. |
| T71 | Imported functionality | Sampled Guest isolation and IT reachability operate as expected. |
| T72 | Cleaned export | Engineering regression succeeds after importing the final cleaned export. |

## 12. Regression procedure

Use the [verification script](../scripts/verification_tests.py) from Campus-Client. Move its connection to the intended VLAN and verify its IP address, default route and DNS settings before each test. Configure a temporary static address when testing VLAN 110.

Run the script for each of VLANs 101, 102, 103, 110, 120 and 130. Choose the corresponding VLAN when prompted. Keep the representative VPCS test targets online and verify their addresses.

The script evaluates 15 reachability checks and three DNS checks per VLAN against VLAN-specific expected outcomes. It also launches interactive SFTP and SMB clients and a curl HTTP request for manual verification. Those application checks are not included in the automated pass/fail counts.

The final acceptance criteria are zero unexpected automated outcomes, expected manual service behavior, correct DHCP and routing configuration, and successful restart/import checks in the lab environment.

See the [deployment guide](deployment-guide.md) for exact test commands and the [results](validation-results.md) for the saved output.
