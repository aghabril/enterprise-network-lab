FROM campus-base:1.0

RUN apt-get update && \
    apt-get install -y \
        openssh-server \
        openssh-client \
        nginx && \
    rm -rf /var/lib/apt/lists/*

CMD ["/bin/bash"]