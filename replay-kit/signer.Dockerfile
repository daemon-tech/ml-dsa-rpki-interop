# Full-corpus reconstruction, signer image: the pinned liboqs image of the earlier report
# (pq-rpki-resign v1.0.0, pipeline/Dockerfile.liboqs) plus the signer helper modules in signer/.
FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391

ARG LIBOQS_TAG=0.16.0
ARG LIBOQS_PYTHON=0.16.0.2
ARG ASN1CRYPTO=1.5.1
ARG CRYPTOGRAPHY=51.0.0

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    LD_LIBRARY_PATH=/usr/local/lib \
    PYTHONPATH=/opt/signer

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip python3-venv git cmake ninja-build build-essential libssl-dev ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth=1 --branch ${LIBOQS_TAG} https://github.com/open-quantum-safe/liboqs.git /tmp/liboqs \
    && cmake -S /tmp/liboqs -B /tmp/liboqs/build -GNinja -DBUILD_SHARED_LIBS=ON -DOQS_DIST_BUILD=ON \
       -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr/local \
    && cmake --build /tmp/liboqs/build \
    && cmake --install /tmp/liboqs/build \
    && git -C /tmp/liboqs rev-parse HEAD > /usr/local/share/liboqs-commit.txt \
    && rm -rf /tmp/liboqs && ldconfig

RUN pip3 install --no-cache-dir --break-system-packages \
    liboqs-python==${LIBOQS_PYTHON} asn1crypto==${ASN1CRYPTO} cryptography==${CRYPTOGRAPHY}

COPY signer/ /opt/signer/
WORKDIR /w
CMD ["/bin/sh"]