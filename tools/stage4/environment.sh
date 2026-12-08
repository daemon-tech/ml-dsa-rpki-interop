#!/bin/sh
# Record the Stage 4 verifier environment (binary hash, crate versions, linked libraries).
sha256sum /usr/local/bin/mldsa-awslc-verify
grep -A1 -E '^name = "aws-lc-(rs|sys)"' /opt/stage4/Cargo.lock
echo "ldd:"; ldd /usr/local/bin/mldsa-awslc-verify
python3 -c 'import asn1crypto; print("asn1crypto", asn1crypto.__version__)'