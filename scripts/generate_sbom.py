#!/usr/bin/env python3
"""
Deterministic CycloneDX v1.5 SBOM generator for REMI IA Core.
Zero external dependencies (Python standard library only) for air-gapped reproducibility.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_SBOM = ROOT / "sbom" / "remi-ia-core-sbom.cdx.json"
REQ_FILE = ROOT / "requirements.txt"


def parse_requirements(path: Path) -> list[dict]:
    if not path.exists():
        return []
    components = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-r"):
            continue
        match = re.match(r"^([A-Za-z0-9_.\-]+)(?:\[[^\]]+\])?(.*)$", line)
        if not match:
            continue
        name, spec = match.group(1), match.group(2).strip()
        version = spec.lstrip("=<>!~") if spec else "unspecified"
        purl_ver = f"@{version}" if re.match(r"^[0-9]", version) else ""
        components.append({
            "type": "library",
            "bom-ref": f"pypi:{name.lower()}:{version}",
            "name": name,
            "version": version,
            "purl": f"pkg:pypi/{name.lower()}{purl_ver}",
            "properties": [
                {"name": "remi:source-manifest", "value": "requirements.txt"},
                {"name": "remi:constraint", "value": spec or "*"},
            ],
        })
    return components


def build_sbom() -> dict:
    seen = set()
    components = []
    for comp in parse_requirements(REQ_FILE):
        if comp["bom-ref"] not in seen:
            seen.add(comp["bom-ref"])
            components.append(comp)

    components.sort(key=lambda c: c["bom-ref"])

    return {
        "$schema": "http://cyclonedx.org/schema/bom-1.5.schema.json",
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": "urn:uuid:7a477c19-9278-47f9-8a36-1e6e1aca4079",
        "version": 1,
        "metadata": {
            "component": {
                "type": "application",
                "bom-ref": "remi-ia-core@1.0.0",
                "name": "remi-ia-core",
                "version": "1.0.0",
                "licenses": [{"license": {"id": "MIT"}}],
                "purl": "pkg:github/Jramone3/REMI_IA_Core@v1.0.0",
            },
            "properties": [
                {"name": "nlnet:grant-application", "value": "2026-11-0db (CodeSupply_Fund)"},
                {"name": "security:gpg-key-id", "value": "7A477C199278F7F9"},
                {"name": "security:gpg-fingerprint", "value": "8A361E6E1ACA4077898B9B5A7A477C199278F7F9"},
                {"name": "architecture:mode", "value": "sovereign-local-first-airgapped"},
            ],
        },
        "components": components,
    }


def main() -> None:
    OUT_SBOM.parent.mkdir(parents=True, exist_ok=True)
    sbom = build_sbom()
    payload = json.dumps(sbom, indent=2, ensure_ascii=False) + "\n"
    OUT_SBOM.write_text(payload, encoding="utf-8")
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    print(f"[OK] Generated {OUT_SBOM.relative_to(ROOT)} ({len(sbom['components'])} components)")
    print(f"[OK] SHA256: {digest}")


if __name__ == "__main__":
    main()
