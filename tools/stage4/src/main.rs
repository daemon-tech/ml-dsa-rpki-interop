//! Independent ML-DSA-65 check of RPKI objects with AWS-LC (aws-lc-rs), no OpenSSL and no liboqs.
//! Reads binary records on stdin (written by extract.py, which only parses ASN.1) and decides
//! every algorithm-identifier, digest, manifest-hash and signature check here.
//! Record: u8 kind, then length-prefixed (u32 BE) fields.
//!   1 SIG    : object, check, alg_der, public_key_spki_alg_der, public_key, message, signature
//!   2 DIGEST : object, check, digest_alg_der, data, expected   (SHA-512, CMS message digest)
//!   3 MFTHASH: object, check, data, expected                    (SHA-256, manifest file entry)
//!   4 ABSENT : object, check                                    (missing file or unknown issuer key)
use aws_lc_rs::digest;
use aws_lc_rs::signature::UnparsedPublicKey;
use aws_lc_rs::unstable::signature::ML_DSA_65;
use std::collections::BTreeMap;
use std::io::{self, BufReader, Read, Write};

// AlgorithmIdentifier { id-ml-dsa-65 } with parameters absent (RFC 9881, RFC 9882)
const MLDSA65: &[u8] = &[0x30, 0x0b, 0x06, 0x09, 0x60, 0x86, 0x48, 0x01, 0x65, 0x03, 0x04, 0x03, 0x12];
// id-sha512, parameters absent or NULL (RFC 5754: accept both)
const SHA512_ABSENT: &[u8] = &[0x30, 0x0b, 0x06, 0x09, 0x60, 0x86, 0x48, 0x01, 0x65, 0x03, 0x04, 0x02, 0x03];
const SHA512_NULL: &[u8] = &[0x30, 0x0d, 0x06, 0x09, 0x60, 0x86, 0x48, 0x01, 0x65, 0x03, 0x04, 0x02, 0x03, 0x05, 0x00];

fn field<R: Read>(r: &mut R) -> io::Result<Vec<u8>> {
    let mut n = [0u8; 4];
    r.read_exact(&mut n)?;
    let mut v = vec![0u8; u32::from_be_bytes(n) as usize];
    r.read_exact(&mut v)?;
    Ok(v)
}

fn main() -> io::Result<()> {
    let mut r = BufReader::with_capacity(1 << 20, io::stdin().lock());
    let mut fails = io::BufWriter::new(std::fs::File::create(std::env::args().nth(1).unwrap_or("failures.tsv".into()))?);
    let mut checks: BTreeMap<String, [u64; 2]> = BTreeMap::new();
    let mut objects: BTreeMap<String, bool> = BTreeMap::new();
    loop {
        let mut k = [0u8; 1];
        if r.read(&mut k)? == 0 { break; }
        let object = String::from_utf8_lossy(&field(&mut r)?).into_owned();
        let check = String::from_utf8_lossy(&field(&mut r)?).into_owned();
        let (ok, why) = match k[0] {
            1 => {
                let alg = field(&mut r)?; let kalg = field(&mut r)?; let pk = field(&mut r)?;
                let msg = field(&mut r)?; let sig = field(&mut r)?;
                if alg != MLDSA65 { (false, "signature algorithm is not ML-DSA-65 with absent parameters") }
                else if kalg != MLDSA65 { (false, "signer key is not an ML-DSA-65 key with absent parameters") }
                else if UnparsedPublicKey::new(&ML_DSA_65, &pk).verify(&msg, &sig).is_ok() { (true, "") }
                else { (false, "ML-DSA-65 signature does not verify") }
            }
            2 => {
                let alg = field(&mut r)?; let data = field(&mut r)?; let want = field(&mut r)?;
                if alg != SHA512_ABSENT && alg != SHA512_NULL { (false, "digest algorithm is not SHA-512") }
                else if digest::digest(&digest::SHA512, &data).as_ref() == want.as_slice() { (true, "") }
                else { (false, "message digest mismatch") }
            }
            3 => {
                let data = field(&mut r)?; let want = field(&mut r)?;
                if digest::digest(&digest::SHA256, &data).as_ref() == want.as_slice() { (true, "") }
                else { (false, "manifest file hash mismatch") }
            }
            4 => (false, "absent"),
            _ => return Err(io::Error::new(io::ErrorKind::InvalidData, "bad record kind")),
        };
        let e = checks.entry(check.clone()).or_insert([0, 0]);
        e[if ok { 0 } else { 1 }] += 1;
        let o = objects.entry(object.clone()).or_insert(true);
        *o &= ok;
        if !ok { writeln!(fails, "{}\t{}\t{}", object, check, why)?; }
    }
    fails.flush()?;
    let valid = objects.values().filter(|v| **v).count();
    let mut out = String::from("{\"verifier\": \"aws-lc-rs (AWS-LC ML-DSA), no OpenSSL\", \"checks\": {");
    let parts: Vec<String> = checks.iter().map(|(c, v)| format!("\"{}\": {{\"pass\": {}, \"fail\": {}}}", c, v[0], v[1])).collect();
    out += &parts.join(", ");
    out += &format!("}}, \"objects\": {}, \"objects_all_checks_pass\": {}, \"objects_with_a_failed_check\": {}}}", objects.len(), valid, objects.len() - valid);
    println!("{}", out);
    Ok(())
}