FROM campus-base:1.0

RUN apt-get update && \
    apt-get install -y \
        kea-dhcp4-server \
        bind9 \
        samba \
        smbclient && \
    rm -rf /var/lib/apt/lists/*

CMD ["/bin/bash"]