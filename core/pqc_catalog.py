"""REMI NIST Post-Quantum Cryptography (PQC) Standby Catalog & Gateway Readiness.

Maintains a catalog of approved NIST PQC algorithms (FIPS 203, FIPS 204, FIPS 205),
tracks which ones are active vs. in standby for REMI's gateway, allows updating
the catalog as new standards/algorithms emerge, and announces availability to the repo.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from core import pqc_bunker

DEFAULT_CATALOG_PATH = Path("config/nist_pqc_catalog.json")
DEFAULT_REPORT_PATH = Path("config/pqc_readiness_report.json")


def load_catalog(catalog_path: str | Path = DEFAULT_CATALOG_PATH) -> Dict[str, Any]:
    """Load the PQC algorithm catalog JSON file."""
    path = Path(catalog_path)
    if not path.is_file():
        raise FileNotFoundError(f"PQC catalog not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("algorithms"), list):
        raise ValueError("Catalog must contain an 'algorithms' list.")
    return data


def save_catalog(
    catalog: Dict[str, Any], catalog_path: str | Path = DEFAULT_CATALOG_PATH
) -> Path:
    """Save the updated PQC catalog JSON file."""
    path = Path(catalog_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def upsert_algorithm(
    catalog: Dict[str, Any],
    *,
    alg_id: str,
    standard: str,
    family: str,
    role: str,
    security_category: int,
    status: str = "STANDBY",
    gateway_target: str = "gateway_pending_integration",
    notes: str = "",
) -> Dict[str, Any]:
    """Add a new NIST PQC algorithm or update an existing one in the catalog."""
    normalized_status = status.upper()
    if normalized_status not in {"STANDBY", "READY_TO_INSTALL", "ACTIVE"}:
        raise ValueError(f"Unsupported status: {status}")

    entry = {
        "id": alg_id,
        "standard": standard,
        "family": family,
        "role": role,
        "security_category": int(security_category),
        "status": normalized_status,
        "gateway_target": gateway_target,
        "notes": notes,
    }

    algorithms: List[Dict[str, Any]] = catalog.setdefault("algorithms", [])
    for idx, existing in enumerate(algorithms):
        if existing.get("id") == alg_id:
            algorithms[idx] = entry
            return catalog

    algorithms.append(entry)
    return catalog


def mark_algorithm_ready(
    catalog: Dict[str, Any], alg_id: str, status: str = "READY_TO_INSTALL"
) -> Dict[str, Any]:
    """Update status of a cataloged algorithm (e.g., STANDBY -> READY_TO_INSTALL or ACTIVE)."""
    normalized_status = status.upper()
    if normalized_status not in {"STANDBY", "READY_TO_INSTALL", "ACTIVE"}:
        raise ValueError(f"Unsupported status: {status}")

    for item in catalog.get("algorithms", []):
        if item.get("id") == alg_id:
            item["status"] = normalized_status
            return catalog
    raise KeyError(f"Algorithm not found in catalog: {alg_id}")


def sync_from_external_feed(
    catalog: Dict[str, Any], incoming_algorithms: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Merge incoming NIST PQC entries into the catalog while preserving ACTIVE state."""
    existing_by_id = {
        item["id"]: item for item in catalog.get("algorithms", []) if "id" in item
    }
    for incoming in incoming_algorithms:
        alg_id = incoming.get("id")
        if not alg_id:
            continue
        current = existing_by_id.get(alg_id)
        merged = dict(incoming)
        if current and current.get("status") == "ACTIVE":
            merged["status"] = "ACTIVE"
        elif "status" not in merged:
            merged["status"] = "STANDBY"
        existing_by_id[alg_id] = merged

    catalog["algorithms"] = list(existing_by_id.values())
    catalog["updated_at"] = datetime.now(timezone.utc).isoformat()
    return catalog


def build_repo_announcement(
    catalog_path: str | Path = DEFAULT_CATALOG_PATH,
) -> Dict[str, Any]:
    """Build a readiness announcement payload for the REMI repository and gateway."""
    catalog = load_catalog(catalog_path)
    bunker_info = pqc_bunker.pqc_status()
    algorithms = catalog.get("algorithms", [])

    active = [a["id"] for a in algorithms if a.get("status") == "ACTIVE"]
    standby = [a["id"] for a in algorithms if a.get("status") in {"STANDBY", "READY_TO_INSTALL"}]

    return {
        "repo_notice": (
            "REMI PQC Catalog synchronized: approved NIST algorithms are staged in "
            "standby and ready for gateway integration when needed."
        ),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "catalog_version": catalog.get("catalog_version", "unknown"),
        "native_runtime_available": bool(bunker_info.get("available")),
        "active_in_bunker": active,
        "standby_for_gateway": standby,
        "total_cataloged": len(algorithms),
    }


def write_repo_announcement(
    catalog_path: str | Path = DEFAULT_CATALOG_PATH,
    report_path: str | Path = DEFAULT_REPORT_PATH,
) -> Path:
    """Write the repository readiness report JSON to disk."""
    report = build_repo_announcement(catalog_path)
    out = Path(report_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def format_human_notice(report: Dict[str, Any]) -> str:
    """Format a human-readable repository announcement."""
    lines = [
        f"[REMI-PQC-CATALOG] {report['repo_notice']}",
        f"  Catalog version : {report['catalog_version']}",
        f"  Runtime PQC     : {'AVAILABLE' if report['native_runtime_available'] else 'STANDBY/UNAVAILABLE'}",
        f"  Active now      : {', '.join(report['active_in_bunker']) or 'none'}",
        f"  Standby/Ready   : {', '.join(report['standby_for_gateway']) or 'none'}",
    ]
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="REMI NIST PQC Standby Catalog CLI")
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG_PATH), help="Path to catalog JSON")
    parser.add_argument("--announce", action="store_true", help="Print & write repo readiness report")
    parser.add_argument("--report-out", default=str(DEFAULT_REPORT_PATH), help="Report output path")
    parser.add_argument("--set-status", nargs=2, metavar=("ALG_ID", "STATUS"), help="Set algorithm status")
    parser.add_argument("--import-json", help="Merge external JSON file with {'algorithms': [...]}")
    args = parser.parse_args(argv)

    catalog = load_catalog(args.catalog)

    if args.import_json:
        external = json.loads(Path(args.import_json).read_text(encoding="utf-8"))
        sync_from_external_feed(catalog, external.get("algorithms", []))
        save_catalog(catalog, args.catalog)

    if args.set_status:
        alg_id, new_status = args.set_status
        mark_algorithm_ready(catalog, alg_id, new_status)
        catalog["updated_at"] = datetime.now(timezone.utc).isoformat()
        save_catalog(catalog, args.catalog)

    report = build_repo_announcement(args.catalog)
    if args.announce or args.set_status or args.import_json:
        write_repo_announcement(args.catalog, args.report_out)
    print(format_human_notice(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
