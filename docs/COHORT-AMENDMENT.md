# Protocol amendment: broader local cohort

Written after seeing the synthetic and four-CA pilot passes, but before obtaining any validation result for the new cohort. This is a feasibility stage between the single pilot and full-corpus validation, not a replacement for the full-corpus gate.

1. Reuse the frozen manifest only if its SHA-256 matches the pilot. Exclude the previously tested publication point. Retain the same eligibility screen: exactly one manifest, exactly one CRL, at least one ROA, and at least one ASPA by filename. Sort by file count and then pathname. Divide into four contiguous equal-count strata (up to one record difference).
2. Within each stratum, sort by SHA-256 of UTF-8 bytes of "paper2-cohort-v1:" followed by the publication-point pathname. Use the first two points from distinct apparent account paths (first two path components); keep distinct account paths across all strata. This is a deterministic stress sample spanning observed sizes, not a random population estimate. Save and hash the ordered selection before generating or testing new signatures.
3. Examine all eight locked points at the pilot's frozen date. No replacement based on closure, time eligibility, RSA results, ML-DSA results, or runtime. Preserve separate counts and reasons for structural rejection, RSA disagreement, PQ-only disagreement, and non-measurable cells. Make an explicit expected VRP and ASPA set from the retained ROA/ASPA payloads before validating. Do not compare only counts.
4. Use the existing offline lab configuration and the same four algorithm-by-validator comparisons as in the main protocol. Process lineages separately to prevent publication-path or ASN collisions. Report whether any lineages share ancestor key IDs; distinct apparent accounts do not imply independent lineages or registries. If all selected source points are APNIC-derived, say so.
5. Freeze exact input and output checksums and verify reruns. This convenience sample cannot establish a full-snapshot agreement rate. Original objects and reissued production-derived fixtures remain local; the public synthetic replay remains separate.


## Amendment 1 (before any new validation)
The first allocation was not feasible: the second rank quartile consisted of
475 four-file points under one apparent account. No cohort objects were
generated, signed or validated. Rank quartiles primarily divided tied
four-file observations by pathname. Use four explicit file-count bands:
4, 5, 6-15, and >=16. Keep the same hash ranking and cross-band account
deduplication and record any short band without borrowing or replacing.
The original selection script and its failed allocation are retained.


## Amendment 2 (2026-12-07, after the case 01 RSA result was observed)
Case 01 (RIPE-derived) failed its RSA control because the transformation reissued the
highest retained CA as the lab trust anchor without making it self-issued: its issuer name
stayed "ripe-ncc-ta" while it was self-signed with AKI equal to SKI. rpki-client requires
issuer == subject to treat a certificate as a trust anchor. The transformation now sets the
lab anchor's issuer name to its subject name (tools/sign/pilot-reissue-rsa-v2.py, tools/sign/pilot-reissue-mldsa-v2.py).
This is a no-op for the seven APNIC-derived cases, whose highest retained CA is the self-issued
apnic-rpki-root-iana-origin certificate (evidence/ripe-fix/ta-self-issued-check.txt), so they
were not rerun. Case 01 was rerun with the same inputs, validators, clock, comparator
and expected set. The v1 failure evidence in evidence/cohort/points/point-01/ is unchanged. Results:
evidence/ripe-fix/EVIDENCE.md and evidence/cohort/cohort-audit-v3.json. No case was replaced.
