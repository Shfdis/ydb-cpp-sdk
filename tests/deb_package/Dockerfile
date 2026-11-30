FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

COPY sdk-verifier-ubuntu-ca.crt /tmp/sdk-verifier-ubuntu-ca.crt
RUN printf '%s\n' 'Acquire::https::CaInfo "/tmp/sdk-verifier-ubuntu-ca.crt";' >/etc/apt/apt.conf.d/92sdk-verifier-ca \
    && sed -i -E 's#http://(archive|security)\.ubuntu\.com/ubuntu/?#https://mirror.yandex.ru/ubuntu/#g' /etc/apt/sources.list.d/ubuntu.sources

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    ca-certificates \
    cmake \
    && rm -rf /var/lib/apt/lists/*

COPY test_project /test_project
COPY component_test /component_test
WORKDIR /test_project
