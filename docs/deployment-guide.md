# Deployment and Reproduction Guide

## 1. Environment

The lab was built and tested using:

- Windows 11 host with Intel Core Ultra 7 processor and 32 GB RAM.
- GNS3 Desktop and GNS3 VM (server version 2.2.62), running in VMware Workstation.
- Cisco IOL router and IOL-L2 switch images.
- Ubuntu 24.04-based Docker containers.
- Wireshark and Python 3 for validation.

The portable project was tested by importing it into the existing GNS3 environment. A completely fresh installation, different image versions or other hypervisors have not been validated.

**Lab credentials:** The portable project deliberately retains lab-only credentials, Samba authentication data, the Engineering password hash, SSH host keys and the self-signed TLS certificate/private key so the isolated lab can be tested without recreating everything. They are not production credentials. Do not reuse them or expose these services on a public or production network.

## 2. Required Cisco images

Obtain the required compatible Cisco images through authorized channels. They are not distributed in this repository.

| Device | Image filename |
|---|---|
| R1 | `x86_64_crb_linux-adventerprisek9-ms.iol` |
| DSW1, ASW1–ASW3 | `x86_64_crb_linux_l2-adventerprisek9-ms.iol` |

The IOL-L2 image supports the routed port and SVI routing features used by DSW1. Verify compatibility and any required licensing before importing the topology.

## 3. Build Docker images

Build the images on the Docker engine used by the GNS3 VM, not on the Windows host's unrelated local Docker engine. The images are not included in the portable export.

Copy the repository's [docker directory](../docker/) to the GNS3 VM or otherwise make the Dockerfiles available there. From its parent directory, build the base image first, then the service and client images:

```bash
docker build -t campus-base:1.0 docker/campus-base
docker build -t campus-srv1:1.1 docker/campus-srv1
docker build -t campus-srv2:1.0 docker/campus-srv2
docker build -t campus-client:1.0 docker/campus-client
docker images
```

| Image | Purpose |
|---|---|
| campus-base:1.0 | Ubuntu 24.04, basic networking tools and editor |
| campus-srv1:1.1 | Kea DHCP, BIND9, Samba and SMB client |
| campus-srv2:1.0 | Nginx, OpenSSH server/client |
| campus-client:1.0 | DHCP client, SMB/SSH clients, netcat and base tools |

The tags must match the Docker image names referenced by the GNS3 project. Package versions are not pinned beyond the Ubuntu base version, so builds at a later date may produce different software versions.

The validation script requires Python 3 on Campus-Client. Verify `python3 --version`; if it is unavailable in a rebuilt image, add `python3` to the client Dockerfile's package list and rebuild before importing or starting the node. The script also requires ping and dig, plus curl, smbclient and sftp for the interactive service checks.

## 4. Import the portable project

[Download the exported GNS3 project](../gns3/enterprise-network-lab-v1.0.gns3project).

1. Start GNS3 Desktop and ensure the GNS3 VM is fully connected and ready.
2. Verify the required IOL and Docker images are available in the GNS3 environment.
3. Use GNS3's portable project import feature to import the .gns3project file into a new project directory.
4. Resolve any missing image or compute-server mappings if prompted.
5. Inspect the imported topology and ensure all nodes and links are present.
6. Start the network devices, servers and client nodes. Allow time for the services to initialize.
7. Run the initial checks below.

The project was exported without snapshots and without keeping original compute mappings. It includes topology, network device startup configurations, switch VLAN data, VPCS configuration and persistent Docker node data. Cisco images and Docker images must be supplied separately.

An import briefly appeared to hang during testing while the GNS3 VM was not connected; it completed once the VM was ready.

### Initial checks

On R1:

```ios
show ip interface brief
show ip route
ping 8.8.8.8
show ip nat translations
```

On DSW1:

```ios
show ip interface brief
show interfaces trunk
show ip route
show access-lists
```

On both Linux servers:

```bash
ip -4 addr
ip route
ps -e
ss -lntu
tail -n 60 /var/log/start-services.log
```

Expected listeners include UDP 67, TCP/UDP 53 and TCP 445 on SRV1, and TCP 22, 80 and 443 on SRV2. Check that representative clients receive the intended DHCP addresses and can ping their own gateways.

## 5. Configuration references and persistent directories

The imported project already includes persistent node configurations; the independent configuration files in the repository make the implementation inspectable and can assist manual reconstruction.

| Component | Repository source | Destination |
|---|---|---|
| Cisco devices | [config/network](../config/network/) | Corresponding IOS startup configuration |
| Server and client networking | [SRV1](../config/SRV1/network/interfaces), [SRV2](../config/SRV2/network/interfaces), [client](../config/campus-client/network/interfaces) | /etc/network/interfaces |
| Kea | [kea-dhcp4.conf](../config/SRV1/dhcp/kea-dhcp4.conf) | /etc/kea/kea-dhcp4.conf |
| BIND | [DNS files](../config/SRV1/dns/) | /etc/bind/ |
| Samba | [smb.conf](../config/SRV1/samba/smb.conf) | /etc/samba/smb.conf |
| Nginx | [default](../config/SRV2/nginx/default) | /etc/nginx/sites-available/default |
| OpenSSH | [sshd_config](../config/SRV2/sshd/sshd_config) | /etc/ssh/sshd_config |
| Website | [index.html](../config/SRV2/website/index.html) | /var/www/html/index.html |
| Startup scripts | [SRV1](../config/SRV1/startup/start-services.sh), [SRV2](../config/SRV2/startup/start-services.sh) | /root/start-services.sh |

The GNS3 Docker nodes have these additional directories configured as persistent:

| Node | Persistent directories |
|---|---|
| SRV1 | /root, /etc/kea, /var/lib/kea, /etc/bind, /var/cache/bind, /var/lib/bind, /etc/samba, /var/lib/samba, /srv/samba |
| SRV2 | /etc/ssh, /etc/nginx, /var/www, /srv/sftp, /root |
| Campus-Client | /root |

GNS3 separately preserves its node network configuration. Runtime directories under /run are recreated by the scripts on startup.

### Automatic service startup

Both server nodes use the following GNS3 custom start command:

```bash
/bin/bash -c 'setsid /root/start-services.sh </dev/null > /var/log/start-services.log 2>&1 & exec /bin/bash'
```

The scripts validate configuration, reconstruct required runtime directories and accounts, launch their managed services and wait for them. If a managed process terminates, the script exits and cleans up the others. The `setsid` command separates the services from the interactive console session.

Check file permissions if reconstructing the scripts:

```bash
chmod 755 /root/start-services.sh
bash -n /root/start-services.sh
```

If all managed services are confirmed stopped, manually restart with:

```bash
setsid /root/start-services.sh </dev/null > /var/log/start-services.log 2>&1 &
```

Do not start duplicate instances. If one service exits or needs restarting, stop the running startup script and restart the service group, or restart the container. Review the startup log to identify the first failure.

## 6. Recovering application credentials and files if required

The portable project includes the persistent data used by the tested lab. The steps below are for recovery or manual reconstruction, not required after every successful import.

### SRV1: Samba

The lab SMB username is `campususer`; the lab password is `testlab`. This is an intentionally weak test credential for this isolated lab only.

The expected account UID/GID is 2000. If the persistent Samba password database is missing, first ensure the account exists (the startup script can recreate it), then set a new lab SMB password:

```bash
smbpasswd -a campususer
mkdir -p /srv/samba/shared
chown campususer:campususer /srv/samba/shared
chmod 770 /srv/samba/shared
```

Use the chosen lab password when prompted. Samba authentication data is stored under /var/lib/samba, separately from the system user's Linux password.

### SRV2: SFTP

The expected account is `engineering` with UID/GID 2001, home /files and shell /usr/sbin/nologin. The startup script recreates the account if needed, then restores its password from /root/engineering-password.hash.

If the original lab password is unknown or the hash file is missing, create the group/account if necessary:

```bash
getent group engineering >/dev/null || groupadd -g 2001 engineering
id engineering >/dev/null 2>&1 || useradd -u 2001 -g engineering -M -d /files -s /usr/sbin/nologin engineering
passwd engineering
(umask 077; getent shadow engineering | cut -d: -f2 > /root/engineering-password.hash)
chmod 600 /root/engineering-password.hash
```

Set a password exclusively for the lab. Do not commit or reuse a real password or password hash.

If reconstructing the directories:

```bash
mkdir -p /srv/sftp/engineering/files
chown root:root /srv /srv/sftp /srv/sftp/engineering
chmod 755 /srv /srv/sftp /srv/sftp/engineering
chown engineering:engineering /srv/sftp/engineering/files
chmod 700 /srv/sftp/engineering/files
namei -l /srv/sftp/engineering/files
```

Generate SSH host keys with `ssh-keygen -A` if they are missing. Existing imported host keys will otherwise be retained.

### TLS certificate

The project includes a self-signed certificate for srv2.campus.test at /etc/nginx/ssl/srv2.crt and the corresponding private key at /etc/nginx/ssl/srv2.key. The client needs only the public certificate, never the private key.

If rebuilding from scratch and the original certificate is unavailable, create a replacement with a subject alternative name for the hostname and IP:

```bash
mkdir -p /etc/nginx/ssl
chmod 700 /etc/nginx/ssl
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout /etc/nginx/ssl/srv2.key \
  -out /etc/nginx/ssl/srv2.crt \
  -subj "/CN=srv2.campus.test" \
  -addext "subjectAltName=DNS:srv2.campus.test,IP:10.10.0.195"
chmod 600 /etc/nginx/ssl/srv2.key
```

Copy the replacement public certificate to the test client over a trusted lab path and verify it before use. A replacement or expired certificate must be handled explicitly rather than disabling certificate verification.

### Configuration validation

On SRV1:

```bash
kea-dhcp4 -t /etc/kea/kea-dhcp4.conf
named-checkconf -z
testparm -s /etc/samba/smb.conf
```

On SRV2:

```bash
mkdir -p /run/sshd /etc/nginx/sites-enabled
ln -sfn /etc/nginx/sites-available/default /etc/nginx/sites-enabled/default
nginx -t
sshd -t
```

## 7. Running validation

Campus-Client is included as a relocatable test endpoint. The script is available in its persistent /root directory and in the [repository](../scripts/verification_tests.py).

Verify the client is connected to the desired VLAN. Changing an access port to another VLAN may require creating that VLAN on the relevant switch and allowing it on the trunk; alternatively move the client to an existing access port in the desired VLAN. Restore the original connection/configuration when finished.

After moving between DHCP-enabled VLANs, release the previous lease and request a new one:

```bash
dhclient -r eth0
dhclient eth0
ip -4 addr show dev eth0
ip route
cat /etc/resolv.conf
```

If another DHCP client is already active, stop/reconfigure that client instead of running competing clients. Confirm the actual source subnet and gateway before testing.

For Servers VLAN 110, choose an unused static lab address such as 10.10.0.196/28. Stop or release the DHCP client before configuring the address:

```bash
ip -4 addr flush dev eth0
ip addr add 10.10.0.196/28 dev eth0
ip route replace default via 10.10.0.193
printf 'nameserver 10.10.0.194\n' > /etc/resolv.conf
```

When the test is complete, remove the temporary static configuration and return to DHCP in a client VLAN.

### Automated tests

On Campus-Client:

```bash
cd /root
python3 verification_tests.py
```

Select the VLAN actually connected when prompted. Ensure the fixed representative VPCS target addresses used in the script match the current assigned addresses. If DHCP allocations change, update the targets or ensure the original test addresses are in use before interpreting results.

### Manual checks

```bash
# DNS (from an authorized VLAN)
dig @10.10.0.194 srv2.campus.test
dig @10.10.0.194 -x 10.10.0.210
dig @10.10.0.194 google.com +tcp

# SMB (enter lab password when prompted)
smbclient //10.10.0.194/shared -U campususer

# SFTP (Engineering or IT; enter lab password when prompted)
sftp engineering@srv2.campus.test

# HTTP redirect and certificate-validated HTTPS (Engineering or IT)
curl -I http://10.10.0.195
curl --cacert /root/srv2.crt https://srv2.campus.test
```

Compare results with the [validation plan](validation-plan.md), [security policy](security-policy.md) and [final regression](validation-results.md). For a Guest client, test internal DNS and service denies using direct IP addresses where appropriate, since internal names should not resolve.

## 8. Operational notes

- Save IOS configurations using `copy running-config startup-config` when making changes.
- Start GNS3 only once the VM is available. Host sleep/resume may disrupt virtual links or the NAT service; check infrastructure before concluding that an application or ACL has failed.
- If a service does not start, inspect its process, listener and startup log. Refer to [troubleshooting](troubleshooting.md) for the issues encountered.
- Prefer updating software in Dockerfiles and rebuilding the affected image, while preserving durable config and data. A rebuilt image is not a replacement for a backup.
- Avoid publishing proprietary images or production credentials. Keep this lab on an isolated virtual network.
- Import was validated with the existing working GNS3 VM and images. The Docker build and recovery instructions describe how to reconstruct the setup, but a separate fresh-host deployment has not been tested.
