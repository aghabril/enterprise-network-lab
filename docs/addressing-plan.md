# Addressing and DHCP Plan

## 1. Address allocation

The campus network uses the private IPv4 address block `10.10.0.0/24`. Variable Length Subnet Masking (VLSM) is used to allocate appropriately sized subnets based on departmental requirements while conserving address space.

All abbreviated addresses in the following tables use the prefix `10.10.0`.

| VLAN | Name           | Network | Subnet Mask     | Gateway | Usable Range | Broadcast |
| ---- | -------------- | ------- | --------------- | ------- | ------------ | --------- |
| 101  | Sales          | .128/27 | 255.255.255.224 | .129    | .129–.158    | .159      |
| 102  | Engineering    | .0/26   | 255.255.255.192 | .1      | .1–.62       | .63       |
| 103  | Administration | .160/27 | 255.255.255.224 | .161    | .161–.190    | .191      |
| 110  | Servers        | .192/28 | 255.255.255.240 | .193    | .193–.206    | .207      |
| 120  | IT/Management  | .208/28 | 255.255.255.240 | .209    | .209–.222    | .223      |
| 130  | Guest          | .64/26  | 255.255.255.192 | .65     | .65–.126     | .127      |

The first usable address in each VLAN is assigned to its default gateway on DSW1.

### Address utilization

- Total address space: 256 addresses.

- Allocated address space: 228 addresses, including the transit network and network/broadcast addresses.

- Unallocated address space: 28 addresses (`10.10.0.228–10.10.0.255`).

- Address space utilization: 89.1%.

The remaining address space can be divided into the following CIDR blocks for future expansion:

- `10.10.0.228/30`

- `10.10.0.232/29`

- `10.10.0.240/28`

## 2. DHCP scopes

Centralized DHCP services are provided by Kea DHCPv4 on SRV1.

| VLAN | Excluded Usable Addresses | Dynamic Pool | Pool Capacity | Lease Duration |
| ---- | ------------------------- | ------------ | ------------: | -------------- |
| 101  | .129–.133                 | .134–.158    |            25 | 24 hours       |
| 102  | .1–.5                     | .6–.62       |            57 | 24 hours       |
| 103  | .161–.165                 | .166–.190    |            25 | 24 hours       |
| 110  | .193–.206                 | None         |             0 | N/A            |
| 120  | .209–.213                 | .214–.222    |             9 | 24 hours       |
| 130  | .65                       | .66–.126     |            61 | 2 hours        |

The first five usable addresses in each corporate client subnet are excluded from the dynamic pool to accommodate the default gateway and static infrastructure assignments.

These exclusions are implemented through the DHCP pool boundaries rather than client-specific DHCP reservations.

The Guest VLAN excludes only its default gateway to maximize dynamic address availability. The Servers VLAN uses static addressing exclusively and has no DHCP scope.

### DHCP options

| Parameter            | Corporate Clients       | Guest Clients     |
| -------------------- | ----------------------- | ----------------- |
| Subnet mask          | Corresponding VLAN mask | 255.255.255.192   |
| Default gateway      | Corresponding DSW1 SVI  | 10.10.0.65        |
| DNS server           | 10.10.0.194             | 8.8.8.8           |
| Lease duration       | 86,400 seconds          | 7,200 seconds     |
| Renewal timer (T1)   | 12 hours                | 1 hour            |
| Rebinding timer (T2) | 21 hours                | 1 hour 45 minutes |

T1 is calculated at 50% of the lease duration and T2 at 87.5%.

The shorter Guest VLAN lease supports address reuse for transient clients. Guest clients receive a public DNS server to maintain isolation from internal DNS services.

### DHCP relay

DSW1 provides DHCP relay on all five DHCP-enabled VLANs using `ip helper-address 10.10.0.194`.

SRV1 uses the relay agent address (`giaddr`) to identify the appropriate subnet and allocate an address from the corresponding DHCP pool.

Clients can renew existing leases directly with SRV1 using unicast DHCP requests. Broadcast requests, including rebinding requests, are handled through the relay.

Kea lease data is stored persistently to retain lease information across container restarts.

## 3. Static address assignments

| Device | Interface   | IP Address     | Default Gateway |
| ------ | ----------- | -------------- | --------------- |
| SRV1   | eth0        | 10.10.0.194/28 | 10.10.0.193     |
| SRV2   | eth0        | 10.10.0.195/28 | 10.10.0.193     |
| ASW1   | VLAN 120    | 10.10.0.210/28 | 10.10.0.209     |
| ASW2   | VLAN 120    | 10.10.0.211/28 | 10.10.0.209     |
| ASW3   | VLAN 120    | 10.10.0.212/28 | 10.10.0.209     |
| R1     | Ethernet1/0 | 10.10.0.225/30 | Routed          |
| DSW1   | Ethernet1/0 | 10.10.0.226/30 | Routed          |

DSW1's SVI addresses are listed in the VLAN addressing table.

Addresses `10.10.0.196–10.10.0.206` are available for additional static assignments in the Servers VLAN. Address `10.10.0.213` is available for an additional static management assignment.

Both Linux servers use SRV1 (`10.10.0.194`) for DNS resolution.

## 4. Routed transit network

The connection between R1 and DSW1 uses a dedicated point-to-point subnet.

| Parameter   | Address         |
| ----------- | --------------- |
| Network     | 10.10.0.224/30  |
| Subnet mask | 255.255.255.252 |
| R1          | 10.10.0.225     |
| DSW1        | 10.10.0.226     |
| Broadcast   | 10.10.0.227     |

R1 uses a static summary route for `10.10.0.0/24` through DSW1. DSW1 uses a default route through R1 and a Null0 summary route for `10.10.0.0/24` to prevent routing loops involving unallocated internal addresses.

More-specific connected routes take precedence over the Null0 summary route through longest-prefix matching.

## 5. WAN addressing

R1's Ethernet0/0 interface connects to the GNS3 NAT node, which represents the upstream ISP.

The WAN interface receives its IPv4 address, subnet mask and upstream default gateway dynamically through DHCP.

During implementation, the following WAN addressing was observed:

| Parameter          | Observed Value     |
| ------------------ | ------------------ |
| R1 outside address | 192.168.122.118/24 |
| Upstream gateway   | 192.168.122.1      |

These values are environment-dependent and may change following a restart or deployment into another GNS3 environment.

R1 uses PAT to translate internal client addresses to its dynamically assigned outside interface address.

## 6. Verification client addressing

The relocatable Campus-Client Linux container uses DHCP by default and is connected to the Engineering VLAN in the exported topology.

When moving the client between VLANs, its IP address, default route and DNS configuration must be verified before testing.

Testing from the Servers VLAN requires temporary static addressing because no DHCP scope exists for that subnet.

## 7. Configuration references

- [DSW1 configuration](../config/network/DSW1.cfg)

- [R1 configuration](../config/network/R1.cfg)

- [Kea DHCP configuration](../config/SRV1/dhcp/kea-dhcp4.conf)

- [SRV1 network configuration](../config/SRV1/network/interfaces)

- [SRV2 network configuration](../config/SRV2/network/interfaces)

- [Campus client network configuration](../config/campus-client/network/interfaces)

- [Logical topology](../diagrams/logical-topology.png)
