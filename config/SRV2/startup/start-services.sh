#!/bin/bash
# SRV2 - Startup Script
# Path: /root/start-services.sh
set -e

# Recreate runtime directories after container initialization.
echo "Creating runtime directories..."
mkdir -p /run/sshd

# Ensure the Nginx site is enabled after container initialization
# or GNS3 project duplication.
echo "Creating Nginx symbolic link"
mkdir -p /etc/nginx/sites-enabled
ln -sfn /etc/nginx/sites-available/default /etc/nginx/sites-enabled/default

# Recreate the Engineering account with consistent UID/GID values
# to preserve ownership of persistent SFTP files.
if ! getent group engineering > /dev/null; then
    groupadd -g 2001 engineering
fi

if ! id engineering > /dev/null 2>&1; then
    useradd -u 2001 -g engineering -M -d /files -s /usr/sbin/nologin engineering
fi


# Restore the account password from the persistent password hash.
# Abort startup if the hash is missing or empty.
echo "Restoring Engineering password..."

if [ -s /root/engineering-password.hash ]; then
    printf 'engineering:%s\n' "$(cat /root/engineering-password.hash)" | chpasswd -e
else
    echo "Engineering password hash missing or empty." >&2
    exit 1
fi

echo "Validating Nginx configuration..."
nginx -t

echo "Validating sshd configuration..."
sshd -t



echo "Starting nginx..."
nginx -g 'daemon off;' &
NGINX_PID=$!

echo "Starting sshd..."
/usr/sbin/sshd -D -e &
SSHD_PID=$!


# Stop all managed services when the startup script exits.
cleanup() {
    echo "Stopping services..."
    kill "$NGINX_PID" "$SSHD_PID"   2>/dev/null || true
    wait "$NGINX_PID" "$SSHD_PID"  2>/dev/null || true
}

trap cleanup EXIT
trap 'exit 0' TERM INT

echo "Services launched."

# Exit and trigger cleanup if any managed service terminates.
wait -n "$NGINX_PID" "$SSHD_PID"
