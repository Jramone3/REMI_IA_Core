"""Unit tests for REMI Post-Quantum Cryptography (PQC) Bunker."""

from pathlib import Path
import pytest
from core import pqc_bunker

pytestmark = pytest.mark.skipif(
    not pqc_bunker.pqc_status()["available"],
    reason="Native ML-DSA / ML-KEM support not available in this environment",
)


def test_pqc_status_shape():
    status = pqc_bunker.pqc_status()
    assert status["available"] is True
    assert status["signature_alg"] == "ML-DSA-65 (FIPS 204)"
    assert status["kem_alg"] == "ML-KEM-768 (FIPS 203)"


def test_mldsa65_sign_and_verify_bytes():
    priv, pub = pqc_bunker.generate_signing_keypair()
    message = b"REMI SBOM CycloneDX 1.7 - Air-Gapped Payload"
    sig = pqc_bunker.sign_bytes(priv, message)
    assert isinstance(sig, bytes) and len(sig) > 0
    assert pqc_bunker.verify_bytes(pub, message, sig) is True
    assert pqc_bunker.verify_bytes(pub, message + b"tampered", sig) is False


def test_mldsa65_seed_and_public_key_roundtrip():
    priv, pub = pqc_bunker.generate_signing_keypair()
    seed = pqc_bunker.export_signing_seed(priv)
    pub_bytes = pqc_bunker.export_verifying_key(pub)

    restored_priv = pqc_bunker.load_signing_seed(seed)
    restored_pub = pqc_bunker.load_verifying_key(pub_bytes)

    msg = b"REMI PQC seed roundtrip check"
    sig = pqc_bunker.sign_bytes(restored_priv, msg)
    assert pqc_bunker.verify_bytes(restored_pub, msg, sig) is True


def test_mldsa65_file_signing_and_verification(tmp_path: Path):
    priv, pub = pqc_bunker.generate_signing_keypair()
    artifact = tmp_path / "sbom-sample.cdx.json"
    artifact.write_text('{"bomFormat": "CycloneDX", "specVersion": "1.7"}', encoding="utf-8")

    sig_file = pqc_bunker.sign_file(priv, artifact)
    assert sig_file.exists()
    assert pqc_bunker.verify_file(pub, artifact, sig_file) is True

    artifact.write_text('{"bomFormat": "CycloneDX", "specVersion": "1.6"}', encoding="utf-8")
    assert pqc_bunker.verify_file(pub, artifact, sig_file) is False


def test_mlkem768_encapsulate_and_decapsulate():
    priv, pub = pqc_bunker.generate_kem_keypair()
    ciphertext, shared_secret_sender = pqc_bunker.encapsulate_secret(pub)
    shared_secret_receiver = pqc_bunker.decapsulate_secret(priv, ciphertext)

    assert len(ciphertext) > 0
    assert len(shared_secret_sender) > 0
    assert shared_secret_sender == shared_secret_receiver
