FROM ubuntu:18.04

ENV DEBIAN_FRONTEND=noninteractive

# Base packages + SSH + Python + build dependencies
RUN apt-get update && apt-get install -y \
    python3 python3-pip openssh-server \
    build-essential libssl-dev libffi-dev python3-dev cargo \
    software-properties-common openssl libsystemd-dev libpcre2-dev \
    git make cmake bison flex pkg-config graphviz doxygen valgrind \
    zlib1g zlib1g-dev libev-dev libavl-dev libprotobuf-c-dev protobuf-c-compiler \
    swig python-dev lua5.2 vim net-tools iputils-ping nano libcurl4-openssl-dev \
    lib32ncurses5-dev man \
    && echo "export LD_LIBRARY_PATH=/lib:/usr/lib:/usr/local/lib" >> ~/.bashrc \
    && mkdir /var/run/sshd \
    && echo 'root:root' | chpasswd \
    && rm -f /etc/ssh/ssh_host_* \
    && ssh-keygen -A \
    && echo "PermitRootLogin yes" >> /etc/ssh/sshd_config \
    && echo "PasswordAuthentication yes" >> /etc/ssh/sshd_config \
    && pip3 install --upgrade pip setuptools setuptools-rust \
    && pip3 install netconf-console2 pyang

# libssh
RUN cd ~ && git clone http://git.libssh.org/projects/libssh.git \
    && cd libssh && git checkout stable-0.8 \
    && mkdir build && cd build \
    && cmake .. -DCMAKE_BUILD_TYPE=MinSizeRel \
    && make -j4 && make install

# cmocka
RUN cd ~ && git clone https://git.cryptomilk.org/projects/cmocka.git \
    && cd cmocka && git checkout tags/cmocka-1.0.1 \
    && mkdir build && cd build \
    && cmake .. -DCMAKE_BUILD_TYPE=MinSizeRel \
    && make && make install

# libyang
RUN cd ~ && git clone https://github.com/CESNET/libyang \
    && cd libyang && git checkout v2.1.4 \
    && mkdir build && cd build \
    && cmake .. -DCMAKE_BUILD_TYPE=MinSizeRel \
    && make -j4 && make install

# libnetconf2
RUN cd ~ && git clone https://github.com/CESNET/libnetconf2.git \
    && cd libnetconf2 && git checkout v2.1.25 \
    && mkdir build && cd build \
    && cmake -DCMAKE_BUILD_TYPE=MinSizeRel -DENABLE_TLS=ON -DENABLE_SSH=ON .. \
    && make -j4 && make install

# sysrepo + custom application_changes_example.c
RUN cd ~ && git clone https://github.com/sysrepo/sysrepo.git \
    && cd sysrepo && git checkout v2.2.12

COPY config/application_changes_example.c /root/sysrepo/examples/

RUN cd ~/sysrepo && mkdir build && cd build \
    && cmake -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX:PATH=/usr .. \
    && make -j4 \
    && ctest && make install \
    && echo "/usr/local/lib" > /etc/ld.so.conf.d/local.conf \
    && ldconfig

ENV LD_LIBRARY_PATH=/usr/local/lib:/usr/lib:/lib

# Netopeer2
RUN cd ~ && git clone https://github.com/CESNET/Netopeer2.git \
    && cd Netopeer2 && git checkout v2.1.42 \
    && mkdir build && cd build \
    && cmake -DCMAKE_BUILD_TYPE=MinSizeRel .. \
    && make -j4 && make install

# Copy custom folders
COPY yang /root/yang
COPY config /root/config
COPY script /root/script
COPY python_rest /root/python_rest

# Set working directory and entry point
WORKDIR /root
ENTRYPOINT ["sh", "/root/script/push-data.sh"]

# Expose ports if needed
# EXPOSE 830
# EXPOSE 22
# EXPOSE 8080
