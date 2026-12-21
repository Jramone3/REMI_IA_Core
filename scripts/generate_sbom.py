#!/usr/bin/env python3
"""
CycloneDX v1.7 SBOM generator for REMI_IA_Core using sbom4python + REMI metadata enrichment.
"""
import hashlib
import importlib.metadata as md
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_SBOM = ROOT / "sbom" / "remi-ia-core-sbom.cdx.json"
REQ_FILE = ROOT / "requirements.txt"

META_COMPONENT = {
    "type": "application",
    "bom-ref": "remi-ia-core@1.0.0",
    "name": "remi-ia-core",
    "version": "1.0.0",
    "licenses": [{"license": {"id": "MIT"}}],
    "purl": "pkg:github/Jramone3/REMI_IA_Core@v1.0.0",
}

REMI_METADATA_PROPERTIES = [
    {"name": "nlnet:grant-application", "value": "2026-11-0db (CodeSupply_Fund)"},
    {"name": "security:gpg-key-id", "value": "7A477C199278F7F9"},
    {"name": "security:gpg-fingerprint", "value": "8A361E6E1ACA4077898B9B5A7A477C199278F7F9"},
    {"name": "architecture:mode", "value": "sovereign-local-first-airgapped"},
]


FALLBACK_META = {
    "ollama": {"license": "MIT", "supplier": "Ollama contributors"},
    "gtts": {"license": "MIT", "supplier": "Pierre Nicolas Durette"},
    "mongomock": {"license": "BSD-3-Clause", "supplier": "mongomock contributors"},
    "motor": {"license": "Apache-2.0", "supplier": "MongoDB, Inc."},
    "pygithub": {"license": "LGPL-3.0-or-later", "supplier": "PyGithub contributors"},
    "pyjwt": {"license": "MIT", "supplier": "José Padilla"},
    "streamlit": {"license": "Apache-2.0", "supplier": "Streamlit Inc.", "force": True},
    "stripe": {"license": "MIT", "supplier": "Stripe, Inc."},
    "twilio": {"license": "MIT", "supplier": "Twilio"},
    "web3": {"license": "MIT", "supplier": "The Ethereum Foundation"},
}




def parse_constraints(req_file: Path) -> dict[str, str]:
    constraints: dict[str, str] = {}
    if not req_file.exists():
        return constraints
    for raw in req_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-r"):
            continue
        line = line.split("#", 1)[0].strip()
        m = re.match(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?\s*(.*)$", line)
        if m:
            pkg = m.group(1).strip().lower()
            spec = m.group(2).strip() or "*"
            constraints[pkg] = spec
    return constraints



def existing_component_versions(sbom_path: Path) -> dict[str, str]:
    versions: dict[str, str] = {}
    if not sbom_path.exists():
        return versions
    try:
        data = json.loads(sbom_path.read_text(encoding="utf-8"))
    except Exception:
        return versions
    for comp in data.get("components", []):
        if isinstance(comp, dict):
            name = str(comp.get("name", "")).strip().lower()
            ver = str(comp.get("version", "")).strip()
            if name and ver:
                versions[name] = ver
    return versions


def pinned_versions(path: Path) -> dict[str, str]:
    versions: dict[str, str] = {}
    if not path.exists():
        return versions
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-r"):
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?\s*==\s*([^\s;#]+)", line)
        if m:
            versions[m.group(1).lower()] = m.group(2).strip()
    return versions


def _merge_existing_component_metadata(sbom: dict, existing_sbom: dict) -> None:
    ex_by_name = {
        c.get("name", "").lower(): c
        for c in existing_sbom.get("components", [])
        if isinstance(c, dict) and c.get("name")
    }
    for comp in sbom.get("components", []):
        if not isinstance(comp, dict):
            continue
        prev = ex_by_name.get(comp.get("name", "").lower())
        if not prev:
            continue
        for field in ("supplier", "description", "cpe", "hashes"):
            if prev.get(field):
                comp[field] = prev[field]
        if prev.get("licenses"):
            comp["licenses"] = prev["licenses"]
        if prev.get("externalReferences"):
            cur_refs = comp.get("externalReferences") or []
            seen = {(r.get("type"), r.get("url")) for r in cur_refs if isinstance(r, dict)}
            merged = list(prev["externalReferences"])
            for r in cur_refs:
                if isinstance(r, dict) and (r.get("type"), r.get("url")) not in seen:
                    merged.append(r)
            comp["externalReferences"] = merged




def _reorder_like(item, ref):
    if isinstance(item, list) and isinstance(ref, list):
        return [
            _reorder_like(elem, ref[idx] if idx < len(ref) else None)
            for idx, elem in enumerate(item)
        ]
    if not isinstance(item, dict) or not isinstance(ref, dict):
        return item
    ordered: dict = {}
    for k in ref.keys():
        if k in item:
            ordered[k] = _reorder_like(item[k], ref.get(k))
    for k, v in item.items():
        if k not in ordered:
            ordered[k] = v
    return ordered


def enrich_sbom(
    sbom: dict,
    constraints: dict[str, str],
    pins: dict[str, str] | None = None,
    existing_vers: dict[str, str] | None = None,
    existing_sbom: dict | None = None,
) -> dict:
    pins = pins or {}
    existing_vers = existing_vers or {}
    existing_sbom = existing_sbom or {}
    _merge_existing_component_metadata(sbom, existing_sbom)

    sbom["bomFormat"] = "CycloneDX"
    sbom["specVersion"] = "1.7"
    sbom["$schema"] = "http://cyclonedx.org/schema/bom-1.7.schema.json"

    meta = sbom.setdefault("metadata", {})
    if existing_sbom.get("serialNumber") and not sbom.get("serialNumber"):
        sbom["serialNumber"] = existing_sbom["serialNumber"]
    elif existing_sbom.get("serialNumber"):
        sbom["serialNumber"] = existing_sbom["serialNumber"]
    ex_ts = existing_sbom.get("metadata", {}).get("timestamp")
    if ex_ts:
        meta["timestamp"] = ex_ts
    meta["component"] = META_COMPONENT
    existing_props = {p.get("name"): p for p in meta.get("properties", []) if isinstance(p, dict)}
    for prop in REMI_METADATA_PROPERTIES:
        existing_props[prop["name"]] = prop
    meta["properties"] = list(existing_props.values())

    for comp in sbom.get("components", []):
        if not isinstance(comp, dict):
            continue
        raw_name = str(comp.get("name", "")).strip()
        norm_name = raw_name.lower()

        if norm_name in existing_vers:
            comp["version"] = existing_vers[norm_name]
        elif not comp.get("version") and raw_name:
            try:
                comp["version"] = md.version(raw_name)
            except md.PackageNotFoundError:
                if norm_name in pins:
                    comp["version"] = pins[norm_name]

        if comp.get("version") and comp.get("purl"):
            base_purl = str(comp["purl"]).split("@", 1)[0]
            comp["purl"] = f"{base_purl}@{comp['version']}"

        for occ in comp.get("evidence", {}).get("occurrences", []):
            if isinstance(occ, dict) and isinstance(occ.get("location"), str):
                if occ["location"].endswith("/requirements.txt") or occ["location"] == "requirements.txt":
                    occ["location"] = "requirements.txt"

        fb = FALLBACK_META.get(norm_name)
        if fb:
            if fb.get("force") or not comp.get("licenses"):
                comp["licenses"] = [{"license": {"id": fb["license"], "acknowledgement": "declared"}}]
            if fb.get("force") or not comp.get("supplier"):
                comp["supplier"] = {"name": fb["supplier"]}
            if fb.get("force"):
                comp.pop("description", None)
                comp.pop("cpe", None)
                if isinstance(comp.get("externalReferences"), list):
                    comp["externalReferences"] = [
                        r for r in comp["externalReferences"]
                        if isinstance(r, dict) and r.get("type") != "website"
                    ]

        c_props = [
            p for p in comp.get("properties", [])
            if isinstance(p, dict)
            and not str(p.get("name", "")).startswith("remi:")
            and p.get("name") != "python_version"
        ]
        c_props.append({"name": "remi:source-manifest", "value": "requirements.txt"})
        c_props.append({"name": "remi:constraint", "value": constraints.get(norm_name, "*")})
        comp["properties"] = c_props

    existing_comps_by_name = {
        str(c.get("name", "")).strip().lower(): c
        for c in (existing_sbom.get("components") or [])
        if isinstance(c, dict) and c.get("name")
    }
    if isinstance(sbom.get("components"), list):
        sbom["components"] = [
            _reorder_like(
                c,
                existing_comps_by_name.get(str(c.get("name", "")).strip().lower()),
            )
            if isinstance(c, dict)
            else c
            for c in sbom["components"]
        ]
    if isinstance(existing_sbom, dict) and existing_sbom:
        sbom = _reorder_like(sbom, existing_sbom)

    return sbom



def _resolve_sbom4python_cmd() -> list[str]:
    for cand in (
        shutil.which("sbom4python"),
        str(Path(sys.executable).resolve().parent / "sbom4python"),
        str(Path.home() / ".local" / "bin" / "sbom4python"),
    ):
        if cand and Path(cand).exists():
            return [cand]
    return [sys.executable, "-m", "sbom4python.cli"]


def run_sbom4python(req_file: Path) -> dict:
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        cmd = _resolve_sbom4python_cmd() + [
            "--sbom", "cyclonedx",
            "--format", "json",
            "-r", str(req_file),
            "-o", str(tmp_path),
        ]
        subprocess.run(cmd, check=True)
        return json.loads(tmp_path.read_text(encoding="utf-8"))
    finally:
        if tmp_path.exists():
            tmp_path.unlink()



def _strip_volatile_component_fields(sbom: dict) -> None:
    for comp in sbom.get("components", []):
        if not isinstance(comp, dict):
            continue
        comp.pop("hashes", None)
        props = comp.get("properties")
        if isinstance(props, list):
            comp["properties"] = [
                pr for pr in props
                if not (isinstance(pr, dict) and pr.get("name") == "License Comments")
            ]


def main() -> None:
    OUT_SBOM.parent.mkdir(parents=True, exist_ok=True)
    existing_sbom = json.loads(OUT_SBOM.read_text(encoding="utf-8")) if OUT_SBOM.exists() else {}
    existing_vers = existing_component_versions(OUT_SBOM)
    constraints = parse_constraints(REQ_FILE)
    pins = pinned_versions(REQ_FILE)
    sbom = run_sbom4python(REQ_FILE)
    sbom = enrich_sbom(sbom, constraints, pins, existing_vers, existing_sbom)
    _strip_volatile_component_fields(sbom)
    payload = json.dumps(sbom, indent=2, ensure_ascii=False) + "\n"
    OUT_SBOM.write_text(payload, encoding="utf-8")
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    print(f"[OK] Generated {OUT_SBOM.relative_to(ROOT)} (specVersion={sbom.get('specVersion')}, components={len(sbom.get('components', []))})")
    print(f"[OK] SHA256: {digest}")


if __name__ == "__main__":
    main()
