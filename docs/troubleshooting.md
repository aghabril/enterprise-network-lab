# Troubleshooting and Lessons Learned

This document records selected technical investigations from the implementation. It focuses on the symptoms, reasoning, evidence, corrective actions and verification rather than listing every configuration mistake. Suspected platform-specific causes are identified as hypotheses where the exact cause was not established.

## 1. Access switch management connectivity

**Symptom:** An access switch could be reached within the IT/Management VLAN but not from other VLANs. ASW1 could ping its local gateway (10.10.0.209) and a management host, but could not ping an Engineering host.

**Investigation:**

- Verified the management SVI was up with address 10.10.0.210/28, and that the configured default gateway was 10.10.0.209.
- Examined `show ip route`. A routing table was present but had no default route.
- Inspected `show running-config all | include ip routing`. IP routing was enabled by default on the IOL-L2 image even though it did not appear in ordinary running-config output.
- Disabled routing and confirmed the configured default gateway appeared in `show ip route`. Remote pings still failed.
- Verified the mask, tested the return path from DSW1 using an extended ping sourced from the management SVI, and inspected ARP behavior with Wireshark.
- Observed ASW1 ARPing directly for the remote destination, 10.10.0.10, instead of forwarding via its default gateway. Clearing the ARP cache and reloading did not resolve the behavior.

The key observation was that a host should resolve the next-hop gateway's MAC address for an off-subnet destination, not ARP directly for the remote IP address.

**Resolution:** Enabled IP routing and configured a static default route via 10.10.0.209:

```ios
ip routing
ip route 0.0.0.0 0.0.0.0 10.10.0.209
```

Applied the same management approach to the access switches. Remote management reachability then worked. The behavior was consistent with an image-specific default-gateway handling issue, but the underlying IOL implementation was not independently established.

**Lesson:** Check both explicit and default device settings. A packet capture can reveal an incorrect forwarding decision even when the visible interface and gateway configuration appear correct.

## 2. Static routing loop and Null0

**Symptom:** The summary route on R1 and default route on DSW1 could forward packets for unused campus addresses back to one another.

**Reasoning:** R1 has a static route for 10.10.0.0/24 pointing to DSW1. DSW1 has connected routes for the allocated VLANs and a default route back to R1. If an address such as 10.10.0.241 has no more-specific connected route, DSW1 would use its default route, and R1 would use its summary route again.

**Resolution:** Configured a discard route on DSW1:

```ios
ip route 10.10.0.0 255.255.255.0 Null0
```

Connected subnet routes are preferred through longest-prefix matching; only destinations that lack a more-specific applicable route use Null0.

**Verification:** A controlled capture was made before, during and after temporarily removing the discard route. With the route removed, repeated copies of the same ICMP echo requests were visible with decreasing TTL. When the forwarding router decremented the TTL to zero, it generated ICMP time exceeded rather than forwarding the packet. Restoring Null0 removed the loop and returned unreachable responses.

![Routing loop capture](../captures/routing/routing-loop.png)

[Full capture](../captures/routing/routing-loop.pcapng)

| Frames | State |
|---|---|
| 1–10 | Null0 present |
| 11–1290 | Null0 removed; loop and decreasing TTL observed |
| 1291–1300 | Null0 restored |

**Lesson:** TTL prevents a packet circulating indefinitely, but does not prevent routing loops. The route table and longest-prefix matching must be examined together to understand how loops arise and how a discard route prevents them.

## 3. WAN connectivity and PAT

**Symptom:** R1 could ping an external address but internal clients initially could not.

**Investigation:** Confirmed R1 had DHCP-assigned WAN addressing and a default route, DSW1 could route toward R1, and R1 had a return route to the campus /24. The difference in behavior between R1 and internal clients localized the missing function to edge translation rather than the upstream link.

**Resolution:** Implemented PAT on R1 with Ethernet1/0 as inside, Ethernet0/0 as outside, and the campus /24 as the eligible source network.

**Verification:** Before applying the final ACLs, each VLAN could reach 8.8.8.8. Examined the NAT translation table and compared Wireshark captures on both interfaces. Multiple private sources became the same WAN source address, while ICMP identifiers distinguished translations. The IP destination stayed the same and forwarding decremented TTL.

[Inside capture](../captures/pat/pat-inside.pcapng) | [Outside capture](../captures/pat/pat-outside.pcapng)

**Lesson:** Establish external reachability from the router first, then trace internal forwarding and translation. NAT configuration and security authorization are separate concerns.

## 4. Docker image and data persistence

**Symptom:** Packages installed interactively in Docker containers appeared to survive a simple stop/start, but were lost following a full GNS3 VM shutdown. Some configurations required reinstallation.

**Investigation:** Created a test file in /root and compared persistence behavior across container and VM restarts. Per-node persistent directories retained the file, whereas relying on the container's writable layer did not reliably preserve installed packages in the lab workflow.

**Resolution:** Built a reusable Ubuntu-based image and service-specific images using Dockerfiles. Applications are installed during image construction. Per-container persistent directories store configuration, leases, accounts or password data, service files and startup scripts. Runtime directories are recreated at startup.

See [Dockerfiles](../docker/) and the [deployment guide](deployment-guide.md).

**Lesson:** Distinguish the immutable image, the container's writable layer and persistent volumes. Rebuild images to change installed software; retain durable configuration and data outside the ephemeral runtime state.

## 5. Console interrupts stopping server services

**Symptom:** After automatic container startup, pressing Ctrl+C at the interactive console caused DHCP, DNS and Samba to disappear. Manually launching the script in the background did not reproduce the problem.

**Investigation:** Compared `ps -e` before and after the interrupt. The managed services and script disappeared together during the automatic-start case. The startup script already used `wait -n` and an EXIT cleanup handler, which explained why all child services could stop after one termination. A shared console process group was suspected; the exact signal propagation was not independently traced.

**Resolution:** Started the service script in a separate session using `setsid` and redirected standard input/output and errors:

```bash
/bin/bash -c 'setsid /root/start-services.sh </dev/null > /var/log/start-services.log 2>&1 & exec /bin/bash'
```

**Verification:** Retested console interrupts after startup. The detached services remained running. Deliberately terminating the startup script stopped the managed processes cleanly.

**Lesson:** Backgrounding and detaching a job are not equivalent. Process groups, sessions and signal handling matter in container startup. The script intentionally stops all managed services if one exits; it is not a restart supervisor.

## 6. SFTP chroot and directory permissions

**Symptom:** SFTP authentication succeeded, but a test file present in the server's writable directory was not visible through the SFTP session.

**Investigation:** Compared the local directory listing with the remote SFTP listing and examined each component using:

```bash
namei -l /srv/sftp/engineering/files
```

The writable directory had read and write permissions but no execute permission (mode 600). Unlike a regular file, a directory requires execute permission to traverse it and access entries within it.

**Resolution:** Preserved root ownership and non-writable permissions on the chroot root and its parent components. Set the writable subdirectory to engineering ownership and mode 700:

```bash
chown engineering:engineering /srv/sftp/engineering/files
chmod 700 /srv/sftp/engineering/files
```

**Verification:** SFTP could list and transfer files. The account remained confined to its designated chroot and could write only within the intended writable directory.

**Lesson:** Linux directory permissions are not interpreted exactly like file permissions. For OpenSSH chroot confinement, the chroot path must be root-owned and not writable by group or others; provide a separate writable directory below it.

## 7. Nginx running without a listening socket after project duplication

**Symptom:** Following a GNS3 Save As operation, the Nginx process was running but the web server did not respond. SFTP still worked.

**Investigation:**

- Confirmed the Nginx process existed.
- Used `ss -lnt` to check listening TCP sockets and found neither port 80 nor 443.
- Examined /etc/nginx. The configuration in sites-available/default and the TLS certificate/key were present, but the sites-enabled directory and its symbolic link were missing.
- `nginx -t` succeeded because the wildcard include did not load an enabled site; syntactic validity did not guarantee that a listener was configured.

**Resolution:** Recreated the directory and link manually, then added the following to SRV2's startup script:

```bash
mkdir -p /etc/nginx/sites-enabled
ln -sfn /etc/nginx/sites-available/default /etc/nginx/sites-enabled/default
```

**Verification:** Nginx listened on both configured ports and the website worked again after restart. The automatic startup script now recreates the link before validation.

GNS3 duplication appears to have omitted the symbolic link or directory in this instance; the exact copying implementation was not investigated.

**Lesson:** Verify that a service is actually listening before assuming a firewall or application problem. Understanding the difference between a configuration file and the link that enables it helped identify the issue.

## 8. Intermittent SRV1 startup and stale Kea PID file

**Symptom:** Following a lab restart, clients could not obtain DHCP leases. The network infrastructure was running, but all three SRV1 services were absent. A manual startup temporarily restored service.

**Investigation:** The startup log indicated that Kea considered an instance already running. Examined the PID file and process list:

```bash
cat /run/kea/kea-dhcp4.kea-dhcp4.pid
ps -e
pgrep -a kea-dhcp4
ps -p 186 -o pid,ppid,args
```

The PID file contained 186, but no running Kea process or process at that PID was found. Kea exited and the startup script's fail-fast cleanup stopped the other services. A BIND assertion failure was also observed during a startup attempt. The stale PID file was the actionable issue; an incomplete shutdown or PID reuse was suspected but not proven.

**Resolution:** Added a guard to avoid duplicate Kea processes, followed by removal of the stale PID file when Kea is not running:

```bash
if pgrep -x kea-dhcp4 > /dev/null; then
    echo "Kea is already running. Aborting startup." >&2
    exit 1
fi

rm -f /run/kea/kea-dhcp4.kea-dhcp4.pid
```

[SRV1 startup script](../config/SRV1/startup/start-services.sh)

**Verification:** Stopped and started SRV1 independently three times, then restarted the complete topology several times. Services started and the Engineering verification script passed. This resolved the observed symptom in the tested runs, although it does not prove the issue cannot recur.

**Lesson:** When several services fail together, inspect their common startup process. A stale PID file is not proof that a process still exists; cross-check the process list before removing it.

## 9. Misleading reachability after moving a test client

**Symptom:** After connecting the relocatable Linux client to the Sales VLAN, a ping to an Engineering address (10.10.0.6) succeeded unexpectedly.

**Investigation:** A Wireshark capture showed no echo-request packets leaving the client. This localized the issue to the local host rather than a missing ACL. Inspection revealed that 10.10.0.6 was still assigned to the test client from its previous Engineering connection.

**Resolution:** Released/renewed DHCP and verified that the client received the correct address and default route for the new VLAN before testing again. For future moves, inspect:

```bash
ip -4 addr show dev eth0
ip route
ip neigh
ip route get 10.10.0.6
```

**Lesson:** Pinging a locally assigned address can succeed without sending any traffic onto the network. Check the actual source address, route and packet capture before treating unexpected connectivity as an ACL failure.

## 10. HTTPS access policy and ICMP administrative prohibition

**Symptom / test:** Engineering could access the web server over HTTPS whereas Sales could not, as required by the access policy.

**Investigation:** Compared a permitted Engineering connection with a Sales connection attempt. Engineering showed a three-way TCP handshake followed by TLS. Sales showed a TCP SYN and an ICMP destination-unreachable response from its gateway indicating administrative filtering.

![Sales denied HTTPS](../captures/acl/sales-acl-denied-https.png)

[Sales denied capture](../captures/acl/sales-acl-denied-https.pcapng) | [Engineering permitted capture](../captures/acl/engineering-acl-permitted-https.pcapng)

The ICMP error contains the original packet's IP header and a portion of its payload. That embedded TCP header can match a Wireshark display filter for TCP port 443 even though the outer protocol is ICMP.

**Verification:** The Sales ACL permits DHCP, DNS and SMB but denies remaining internal traffic. The capture's explicit administrative-prohibition message confirms filtering rather than requiring an inference from a generic application timeout.

**Lesson:** Packet captures help distinguish ACL drops or rejections from a server not listening, DNS failure or routing failure. Inspect both the outer and embedded headers of ICMP errors.
