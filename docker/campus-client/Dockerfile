FROM campus-base:1.0

RUN apt-get update && \
    apt-get install -y \
        openssh-client \
        smbclient \
        isc-dhcp-client \
		python3 \
        netcat-openbsd && \
    rm -rf /var/lib/apt/lists/*

CMD ["/bin/bash"]