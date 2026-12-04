"""REMI Post-Quantum Cryptography (PQC) Bunker module.

Provides FIPS 204 (ML-DSA-65) offline artifact/SBOM signing and verification,
plus FIPS 203 (ML-KEM-768) key encapsulation for air-gapped and sovereign workflows.
"""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem


def generate_signing_keypair() -> Tuple[mldsa.MLDSA65PrivateKey, mldsa.MLDSA65PublicKey]:
    """Generate a new ML-DSA-65 signing keypair."""
    private_key = mldsa.MLDSA65PrivateKey.generate()
    return private_key, private_key.public_key()


def export_signing_seed(private_key: mldsa.MLDSA65PrivateKey) -> bytes:
    """Export raw 32-byte seed for offline/air-gapped key backup."""
    return private_key.private_bytes_raw()


def load_signing_seed(seed_bytes: bytes) -> mldsa.MLDSA65PrivateKey:
    """Restore an ML-DSA-65 private key from raw seed bytes."""
    return mldsa.MLDSA65PrivateKey.from_seed_bytes(seed_bytes)


def export_verifying_key(public_key: mldsa.MLDSA65PublicKey) -> bytes:
    """Export raw ML-DSA-65 public verification key bytes."""
    return public_key.public_bytes_raw()


def load_verifying_key(pub_bytes: bytes) -> mldsa.MLDSA65PublicKey:
    """Load an ML-DSA-65 public key from raw bytes."""
    return mldsa.MLDSA65PublicKey.from_public_bytes(pub_bytes)


def sign_bytes(private_key: mldsa.MLDSA65PrivateKey, payload: bytes) -> bytes:
    """Sign arbitrary bytes using ML-DSA-65."""
    if not isinstance(payload, (bytes, bytearray, memoryview)):
        raise TypeError("payload must be bytes-like")
    return private_key.sign(bytes(payload))


def verify_bytes(
    public_key: mldsa.MLDSA65PublicKey, payload: bytes, signature: bytes
) -> bool:
    """Verify an ML-DSA-65 signature offline. Returns False if invalid."""
    if not isinstance(payload, (bytes, bytearray, memoryview)):
        raise TypeError("payload must be bytes-like")
    if not isinstance(signature, (bytes, bytearray, memoryview)):
        raise TypeError("signature must be bytes-like")
    try:
        public_key.verify(bytes(signature), bytes(payload))
        return True
    except InvalidSignature:
        return False


def sign_file(
    private_key: mldsa.MLDSA65PrivateKey,
    target_path: str | Path,
    sig_path: str | Path | None = None,
) -> Path:
    """Sign a file offline and write its detached ML-DSA-65 signature."""
    src = Path(target_path)
    out = Path(sig_path) if sig_path is not None else Path(f"{src}.mldsa65.sig")
    signature = sign_bytes(private_key, src.read_bytes())
    out.write_bytes(signature)
    return out


def verify_file(
    public_key: mldsa.MLDSA65PublicKey,
    target_path: str | Path,
    sig_path: str | Path | None = None,
) -> bool:
    """Verify a file against a detached ML-DSA-65 signature offline."""
    src = Path(target_path)
    sig = Path(sig_path) if sig_path is not None else Path(f"{src}.mldsa65.sig")
    if not src.is_file() or not sig.is_file():
        return False
    return verify_bytes(public_key, src.read_bytes(), sig.read_bytes())


def generate_kem_keypair() -> Tuple[mlkem.MLKEM768PrivateKey, mlkem.MLKEM768PublicKey]:
    """Generate an ML-KEM-768 key encapsulation keypair."""
    private_key = mlkem.MLKEM768PrivateKey.generate()
    return private_key, private_key.public_key()


def encapsulate_secret(
    recipient_public_key: mlkem.MLKEM768PublicKey,
) -> Tuple[bytes, bytes]:
    """Encapsulate a shared secret for a recipient ML-KEM-768 public key.

    Returns (ciphertext, shared_secret).
    """
    shared_secret, ciphertext = recipient_public_key.encapsulate()
    return ciphertext, shared_secret


def decapsulate_secret(
    recipient_private_key: mlkem.MLKEM768PrivateKey, ciphertext: bytes
) -> bytes:
    """Decapsulate a shared secret using the recipient ML-KEM-768 private key."""
    return recipient_private_key.decapsulate(bytes(ciphertext))
