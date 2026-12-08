FROM ubuntu@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends autoconf automake bison build-essential ca-certificates cmake curl git libexpat1-dev libtls-dev libtool pkg-config python3 rsync zlib1g-dev && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --uid 10001 researcher && mkdir -p /lab && chown researcher:researcher /lab
# The lab source is fetched from the pinned upstream commit (marokiki/pqc-rpki-lab fb2c2f9,
# tag draft-yoshikawa-sidrops-pqc-rpki-03) instead of a bundled lab.tar. Same fetch as replay-kit/validators.Dockerfile.
ARG LAB=fb2c2f970226cb0ab1107c2e2a117f078dd9e29a
RUN git init -q /lab-seed && git -C /lab-seed fetch -q --depth 1 https://github.com/marokiki/pqc-rpki-lab.git "${LAB}" && git -C /lab-seed archive FETCH_HEAD | tar -x -C /lab && rm -rf /lab-seed && chown -R researcher:researcher /lab
RUN find /lab -type f \( -name '*.sh' -o -name '*.patch' -o -name '*.py' \) -exec sed -i 's/\r$//' {} +
COPY --chmod=755 stage0.sh /usr/local/bin/mldsa-rpki-stage0
USER researcher
WORKDIR /lab

