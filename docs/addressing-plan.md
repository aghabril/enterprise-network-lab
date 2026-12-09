# Addressing and DHCP Plan

Parent block: 10.10.0.0/24. All abbreviated addresses below use prefix 10.10.0.

| VLAN | Name | Network | Mask | Gateway | Usable | Broadcast |
|---|---|---|---|---|---|---|
| 101 | Sales | .128/27 | 255.255.255.224 | .129 | .129–.158 | .159 |
| 102 | Engineering | .0/26 | 255.255.255.192 | .1 | .1–.62 | .63 |
| 103 | Administration | .160/27 | 255.255.255.224 | .161 | .161–.190 | .191 |
| 110 | Servers | .192/28 | 255.255.255.240 | .193 | .193–.206 | .207 |
| 120 | IT/Management | .208/28 | 255.255.255.240 | .209 | .209–.222 | .223 |
| 130 | Guest | .64/26 | 255.255.255.192 | .65 | .65–.126 | .127 |

Allocated: 228 of 256 addresses, including transit and network/broadcast addresses. Unallocated: .228–.255 (28 addresses, not a single CIDR block; available blocks .228/30, .232/29, .240/28).

## DHCP scopes

| VLAN | Excluded usable addresses | Dynamic pool | Capacity | Planned DHCP clients | Lease |
|---|---|---|---:|---:|---|
| 101 | .129–.133 | .134–.158 | 25 | 20 | 24 h |
| 102 | .1–.5 | .6–.62 | 57 | 40 | 24 h |
| 103 | .161–.165 | .166–.190 | 25 | 15 | 24 h |
| 110 | .193–.206 | None | 0 | 0 | — |
| 120 | .209–.213 | .214–.222 | 9 | 4 | 24 h |
| 130 | .65 | .66–.126 | 61 | 40 | 2 h |

Gateway included in exclusions. SRV1 provides DHCP via DSW relay and direct renewal where applicable. Scope options include subnet mask, corresponding gateway and DNS. Internal DNS 10.10.0.194; Guest public DNS address pending. Lease durations are design defaults to validate. Shorter guest lease supports address reuse.

## Static assignments

| Device | Address | Gateway |
|---|---|---|
| SRV1 | 10.10.0.194/28 | 10.10.0.193 |
| SRV2 | 10.10.0.195/28 | 10.10.0.193 |
| ASW1 | 10.10.0.210/28 | 10.10.0.209 |
| ASW2 | 10.10.0.211/28 | 10.10.0.209 |
| ASW3 | 10.10.0.212/28 | 10.10.0.209 |
| R1 inside | 10.10.0.225/30 | Routed |
| DSW transit | 10.10.0.226/30 | Routed |
| R1 outside | 203.0.113.2/30 | Routed via 203.0.113.1 |
| ISP | 203.0.113.1/30 | Simulated |

DSW SVI addresses are the gateways in the VLAN table. Server reserve .196–.206; management reserve .213. Transit network .224/30, broadcast .227. WAN network 203.0.113.0/30, broadcast 203.0.113.3.
