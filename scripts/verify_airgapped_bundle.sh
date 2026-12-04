#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PUB_KEY="$ROOT_DIR/REMI_BUNKER_PUBLIC_KEY.asc"
SBOM_FILE="$ROOT_DIR/sbom/remi-ia-core-sbom.cdx.json"
SBOM_SIG="${SBOM_FILE}.asc"
SECURITY_DOC="$ROOT_DIR/SECURITY.md"
ROADMAP_DOC="$ROOT_DIR/ROADMAP.md"

echo "=== REMI IA Core: Air-Gapped Supply-Chain Verification ==="

for f in "$PUB_KEY" "$SBOM_FILE" "$SBOM_SIG" "$SECURITY_DOC" "$ROADMAP_DOC"; do
  if [[ ! -s "$f" ]]; then
    echo "[FAIL] Missing or empty required artifact: $f" >&2
    exit 1
  fi
  echo "[OK] Artifact present: ${f#$ROOT_DIR/}"
done

TMP_GNUPG="$(mktemp -d)"
trap 'rm -rf "$TMP_GNUPG"' EXIT
chmod 700 "$TMP_GNUPG"

GNUPGHOME="$TMP_GNUPG" gpg --batch --quiet --import "$PUB_KEY"
FPR="$(GNUPGHOME="$TMP_GNUPG" gpg --batch --with-colons --fingerprint 7A477C199278F7F9 | awk -F: '/^fpr:/ {print $10; exit}')"

if [[ "$FPR" != "8A361E6E1ACA4077898B9B5A7A477C199278F7F9" ]]; then
  echo "[FAIL] GPG fingerprint mismatch! Got: '$FPR'" >&2
  exit 1
fi
echo "[OK] GPG Public Key verified: $FPR"
GNUPGHOME="$TMP_GNUPG" gpg --batch --verify "$SBOM_SIG" "$SBOM_FILE" >/dev/null 2>&1
echo "[OK] Detached GPG signature verified: ${SBOM_SIG#$ROOT_DIR/}"

python3 - "$SBOM_FILE" << 'PY'
import json, sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
assert data.get("bomFormat") == "CycloneDX", "Invalid bomFormat"
assert data.get("specVersion") == "1.7", "Invalid specVersion"
components = data.get("components", [])
assert len(components) >= 3, f"Unexpectedly low component count: {len(components)}"
print(f"[OK] CycloneDX 1.7 SBOM valid ({len(components)} components indexed)")
PY

echo "=== ALL AIR-GAPPED SUPPLY-CHAIN CHECKS PASSED ==="

PQC_PUB_KEY="$ROOT_DIR/REMI_BUNKER_PQC_PUBLIC_KEY.bin"
SBOM_PQC_SIG="${SBOM_FILE}.mldsa65.sig"

if [[ -s "$PQC_PUB_KEY" && -s "$SBOM_PQC_SIG" ]]; then
  PYTHONPATH="$ROOT_DIR" python3 - "$PQC_PUB_KEY" "$SBOM_FILE" "$SBOM_PQC_SIG" << 'PY'
import sys
from pathlib import Path
from core import pqc_bunker

if not pqc_bunker.PQC_AVAILABLE:
    print("[INFO] Native ML-DSA runtime unavailable in this runner; skipping PQC signature check.")
    sys.exit(0)

pub = pqc_bunker.load_verifying_key(Path(sys.argv[1]).read_bytes())
ok = pqc_bunker.verify_file(pub, Path(sys.argv[2]), Path(sys.argv[3]))
assert ok, "ML-DSA-65 signature verification failed for SBOM"
print("[OK] Detached ML-DSA-65 (FIPS 204) signature verified for SBOM")
PY
else
  echo "[INFO] Optional ML-DSA-65 SBOM signature not present yet; skipping PQC file check."
fi
