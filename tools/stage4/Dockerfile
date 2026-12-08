# Stage 4 verifier: AWS-LC ML-DSA via aws-lc-rs; ASN.1 extraction in pure Python (asn1crypto). No OpenSSL in the check path.
FROM rust:1-bookworm AS build
WORKDIR /src
COPY Cargo.toml Cargo.lock ./
COPY src ./src
RUN cargo build --release --locked
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-asn1crypto && rm -rf /var/lib/apt/lists/*
COPY --from=build /src/target/release/mldsa-awslc-verify /usr/local/bin/mldsa-awslc-verify
COPY --from=build /src/Cargo.lock /opt/stage4/Cargo.lock