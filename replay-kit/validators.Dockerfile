# Replay kit, image 1: patched rpki-client and Routinator built from the pinned upstream lab source,
# plus the bundled synthetic inputs. The build needs network access; the replay runs with --network none.
FROM ubuntu@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391
ARG JOBS=8
ARG LAB=fb2c2f970226cb0ab1107c2e2a117f078dd9e29a
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends autoconf automake bison build-essential ca-certificates cmake curl git libexpat1-dev libfaketime libtls-dev libtool pkg-config python3 rsync zlib1g-dev && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --uid 10001 researcher && mkdir -p /lab /lab-seed /out && chown researcher:researcher /lab /lab-seed /out
USER researcher
WORKDIR /lab
RUN git -C /lab-seed init -q && git -C /lab-seed fetch --depth 1 https://github.com/marokiki/pqc-rpki-lab.git "${LAB}" && git -C /lab-seed archive FETCH_HEAD | tar -xf - && find . -type f \( -name '*.sh' -o -name '*.patch' -o -name '*.py' \) -exec sed -i 's/\r$//' {} +
RUN PQC_RPKI_BUILD_JOBS="${JOBS}" CARGO_BUILD_JOBS="${JOBS}" make composite-bootstrap routinator-experimental-bootstrap
RUN mkdir -p /lab/runtime && cp /lab/local/build/rpki-client-composite/src/rpki-client /lab/runtime/ && cp /lab/local/upstream/routinator/target/debug/routinator /lab/runtime/ && dpkg-query -W >/lab/runtime/debian-packages.txt
ENV LD_LIBRARY_PATH=/lab/local/build/openssl-3.6.2-install/lib64
ENV OPENSSL_CONF=/lab/experiments/openssl-composite.cnf
ENV PQC_COMPOSITE_PROVIDER_MODULE=/lab/local/build/composite-provider/composite.so
ENV PYTHONPATH=/lab/src
ENV MLDSA_FIXED_UTC="2026-12-06 21:00:00"
COPY --chown=researcher:researcher tools/validate/ /tools/
COPY --chown=researcher:researcher fixtures/synthetic/ /fixtures/
COPY --chown=researcher:researcher evidence/negative-tests/synthetic/cases/ /cases/
COPY --chown=researcher:researcher fixtures/synthetic/expected.json /expected.json
# tools/validate/stage1-expected.json is a placeholder; validate-stage1.py reads the synthetic expectation from this path (as in tools/drivers/proof-gate.ps1).
COPY --chown=researcher:researcher fixtures/synthetic/expected.json /tools/stage1-expected.json
COPY --chown=researcher:researcher tools/negative-tests/run-validators.py replay-kit/run-in-validators.sh replay-kit/summarize-validators.py /kit/
CMD ["sh", "/kit/run-in-validators.sh"]
