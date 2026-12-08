"""Local ASPA extension for pinned upstream fixture generator; exploratory only."""
import sys
from pathlib import Path
src = Path("/lab/tools/generate_rpki_objects.py")
original = src.read_text()

def replace(old, new):
    global original
    if original.count(old) != 1:
        raise RuntimeError(f"unrecognized source at {old!r}")
    original = original.replace(old, new)

replace("[mft_ext]\nkeyUsage", """[aspa_ext]
keyUsage=critical,digitalSignature
certificatePolicies=critical,1.3.6.1.5.5.7.14.2
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid
crlDistributionPoints=URI:{BASE_URI}ca.crl
authorityInfoAccess=caIssuers;URI:{BASE_URI}ca.cer
subjectInfoAccess=signedObject;URI:{BASE_URI}providers.asa
sbgp-autonomousSysNum=critical,@ca_as
[mft_ext]
keyUsage""")
replace('required = ("ca.cer", "ca.crl", "route.roa", "manifest.mft")',
        'required = ("ca.cer", "ca.crl", "route.roa", "providers.asa", "manifest.mft")')
replace('        cms_targets = (\n', '''        from pqc_rpki_lab import der as aspa_der
        aspa_content = directory / "providers.aspa.econtent"
        aspa_content.write_bytes(aspa_der.sequence(
            aspa_der.tlv(0xa0, aspa_der.integer(1)),
            aspa_der.integer(64496), aspa_der.sequence(aspa_der.integer(64497)),
        ))
        aspa_key, aspa_pem, aspa_cert, aspa_result = issue_ee(
            openssl, directory, config, provider_name, options,
            "aspa-ee", "EXPERIMENTAL ASPA EE", "aspa_ext",
        )
        if aspa_result.returncode:
            raise RuntimeError(reason_for(aspa_result, "ASPA EE certificate failed"))
        aspa_cms = directory / "providers.asa"
        cms_targets = (
            ("ASPA CMS", aspa_content, aspa_cms, "1.2.840.113549.1.9.16.1.49",
             directory / "providers.verified", aspa_pem, aspa_cert, aspa_key),
''')
replace('                    ("route.roa", roa_cms.read_bytes()),',
        '                    ("route.roa", roa_cms.read_bytes()),\n'
        '                    ("providers.asa", aspa_cms.read_bytes()),')
sys.path.insert(0, str(src.parent))
exec(compile(original, str(src), "exec"), {"__name__": "__main__", "__file__": str(src)})

