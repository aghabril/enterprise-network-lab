#!/bin/bash
# SRV1 - Startup Script
# Path: /root/start-services.sh
set -e

# Recreate runtime directories after container initialization.
echo "Creating runtime directories..."
mkdir -p /run/kea
mkdir -p /run/named
mkdir -p /run/samba

# Prevent duplicate Kea instances and remove stale PID files
if pgrep -x kea-dhcp4 > /dev/null; then
    echo "Kea is already running. Aborting startup." >&2
    exit 1
fi

rm -f /run/kea/kea-dhcp4.kea-dhcp4.pid

# Recreate the Samba account with consistent UID/GID values
# to preserve ownership of persistent shared files.
if ! getent group campususer > /dev/null; then
    groupadd -g 2000 campususer
fi

if ! id campususer > /dev/null 2>&1; then
    useradd -u 2000 -g campususer -M -s /usr/sbin/nologin campususer
fi

echo "Validating DHCP configuration..."
kea-dhcp4 -t /etc/kea/kea-dhcp4.conf

echo "Validating DNS configuration..."
named-checkconf -z

echo "Validating Samba configuration..."
testparm -s /etc/samba/smb.conf

echo "Starting Kea DHCP..."
kea-dhcp4 -c /etc/kea/kea-dhcp4.conf &
KEA_PID=$!

echo "Starting BIND DNS..."
named -g -c /etc/bind/named.conf &
BIND_PID=$!

echo "Starting Samba..."
smbd --foreground --no-process-group &
SAMBA_PID=$!

# Stop all managed services when the startup script exits.
cleanup() {
    echo "Stopping services..."
    kill "$KEA_PID" "$BIND_PID" "$SAMBA_PID"  2>/dev/null || true
    wait "$KEA_PID" "$BIND_PID" "$SAMBA_PID" 2>/dev/null || true
}

trap cleanup EXIT
trap 'exit 0' TERM INT

echo "Services launched."

# Exit and trigger cleanup if any managed service terminates.
wait -n "$KEA_PID" "$BIND_PID" "$SAMBA_PID"
