# Planned Validation and Design Review

All tests are pending. Record actual results and supporting evidence during implementation.

| ID | Test | Expected result |
|---|---|---|
| T01 | VLAN membership and trunks | Correct access VLANs and required trunk VLANs; same-VLAN connectivity |
| T02 | Gateway and transit addressing | Correct SVI and /30 addresses; no overlaps |
| T03 | DHCP on five client VLANs | Correct pool, mask, gateway, DNS and lease; renewal works |
| T04 | OSPF | R1–DSW adjacency only; R1 learns six VLAN prefixes; DSW learns default |
| T05 | Default withdrawal | Removing R1 default removes advertised default from DSW; internal routes remain |
| T06 | Employee isolation | New unauthorized interdepartment connections blocked |
| T07 | Shared services | Employee DNS and SMB succeed; unauthorized SSH blocked |
| T08 | Development services | Engineering HTTP/HTTPS/SSH/SFTP succeed; Sales/Admin/Guest denied |
| T09 | Guest isolation | External access and DHCP work; internal services denied except DHCP |
| T10 | Management | IT can administer switches, R1 and servers; unauthorized management denied |
| T11 | PAT | Authorized internal traffic reaches simulated external host; translation visible on R1 |
| T12 | Return traffic | Required replies pass; test limits of stateless ACL enforcement |

Capture relevant show output, packet captures and application-level tests. Ping alone is insufficient to validate service-specific policies. Public DNS and external access tests depend on how the simulated ISP is implemented.

## Review findings
- Subnets are correctly aligned and non-overlapping; all pools meet current estimated demand.
- Management /28 has one spare static address under the selected reservation scheme.
- Guest DHCP renewal requires an explicit exception to the earlier blanket server-deny policy.
- Physical port counts, redundancy, wireless and strict stateful policy are outside the current lab scope.
- Implementation details and server-initiated policy remain open (see network-design and security-policy).

## Design acceptance
Review and approve the baseline, reconcile the draw.io diagram, and then proceed to implementation. Changes should be recorded in the documentation rather than silently introduced.
