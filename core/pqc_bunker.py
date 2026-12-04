"""REMI Post-Quantum Cryptography (PQC) Bunker module.

Provides FIPS 204 (ML-DSA-65) offline artifact/SBOM signing and verification,
plus FIPS 203 (ML-KEM-768) key encapsulation for air-gapped and sovereign workflows.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Tuple

try:
    from cryptography.exceptions import InvalidSignature as _CryptoInvalidSignature
    from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
    PQC_AVAILABLE = True
    _PQC_IMPORT_ERROR: Exception | None = None
except ImportError as exc:  # pragma: no cover
    class _CryptoInvalidSignature(Exception):
        """Fallback exception when cryptography is not installed."""

    mldsa = None  # type: ignore[assignment]
    mlkem = None  # type: ignore[assignment]
    PQC_AVAILABLE = False
    _PQC_IMPORT_ERROR = exc


def _require_pqc() -> None:
    if not PQC_AVAILABLE:
        raise RuntimeError(
            "Native ML-DSA / ML-KEM support is unavailable in this environment."
        ) from _PQC_IMPORT_ERROR


def pqc_status() -> Dict[str, Any]:
    """Return runtime PQC availability metadata."""
    return {
        "available": PQC_AVAILABLE,
        "signature_alg": "ML-DSA-65 (FIPS 204)" if PQC_AVAILABLE else None,
        "kem_alg": "ML-KEM-768 (FIPS 203)" if PQC_AVAILABLE else None,
    }


def generate_signing_keypair() -> Tuple[Any, Any]:
    """Generate a new ML-DSA-65 signing keypair."""
    _require_pqc()
    private_key = mldsa.MLDSA65PrivateKey.generate()
    return private_key, private_key.public_key()


def export_signing_seed(private_key: Any) -> bytes:
    """Export raw seed for offline/air-gapped key backup."""
    _require_pqc()
    return private_key.private_bytes_raw()


def load_signing_seed(seed_bytes: bytes) -> Any:
    """Restore an ML-DSA-65 private key from raw seed bytes."""
    _require_pqc()
    return mldsa.MLDSA65PrivateKey.from_seed_bytes(seed_bytes)


def export_verifying_key(public_key: Any) -> bytes:
    """Export raw ML-DSA-65 public verification key bytes."""
    _require_pqc()
    return public_key.public_bytes_raw()


def load_verifying_key(pub_bytes: bytes) -> Any:
    """Load an ML-DSA-65 public key from raw bytes."""
    _require_pqc()
    return mldsa.MLDSA65PublicKey.from_public_bytes(pub_bytes)


def sign_bytes(private_key: Any, payload: bytes) -> bytes:
    """Sign arbitrary bytes using ML-DSA-65."""
    _require_pqc()
    if not isinstance(payload, (bytes, bytearray, memoryview)):
        raise TypeError("payload must be bytes-like")
    return private_key.sign(bytes(payload))


def verify_bytes(public_key: Any, payload: bytes, signature: bytes) -> bool:
    """Verify an ML-DSA-65 signature offline. Returns False if invalid."""
    _require_pqc()
    if not isinstance(payload, (bytes, bytearray, memoryview)):
        raise TypeError("payload must be bytes-like")
    if not isinstance(signature, (bytes, bytearray, memoryview)):
        raise TypeError("signature must be bytes-like")
    try:
        public_key.verify(bytes(signature), bytes(payload))
        return True
    except _CryptoInvalidSignature:
        return False


def sign_file(
    private_key: Any,
    target_path: str | Path,
    sig_path: str | Path | None = None,
) -> Path:
    """Sign a file offline and write its detached ML-DSA-65 signature."""
    _require_pqc()
    src = Path(target_path)
    out = Path(sig_path) if sig_path is not None else Path(f"{src}.mldsa65.sig")
    signature = sign_bytes(private_key, src.read_bytes())
    out.write_bytes(signature)
    return out


def verify_file(
    public_key: Any,
    target_path: str | Path,
    sig_path: str | Path | None = None,
) -> bool:
    """Verify a file against a detached ML-DSA-65 signature offline."""
    _require_pqc()
    src = Path(target_path)
    sig = Path(sig_path) if sig_path is not None else Path(f"{src}.mldsa65.sig")
    if not src.is_file() or not sig.is_file():
        return False
    return verify_bytes(public_key, src.read_bytes(), sig.read_bytes())


def generate_kem_keypair() -> Tuple[Any, Any]:
    """Generate an ML-KEM-768 key encapsulation keypair."""
    _require_pqc()
    private_key = mlkem.MLKEM768PrivateKey.generate()
    return private_key, private_key.public_key()


def encapsulate_secret(recipient_public_key: Any) -> Tuple[bytes, bytes]:
    """Encapsulate a shared secret for a recipient ML-KEM-768 public key.

    Returns (ciphertext, shared_secret).
    """
    _require_pqc()
    shared_secret, ciphertext = recipient_public_key.encapsulate()
    return ciphertext, shared_secret


def decapsulate_secret(recipient_private_key: Any, ciphertext: bytes) -> bytes:
    """Decapsulate a shared secret using the recipient ML-KEM-768 private key."""
    _require_pqc()
    return recipient_private_key.decapsulate(bytes(ciphertext))
