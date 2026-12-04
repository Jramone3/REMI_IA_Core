"""Unit tests for the REMI NIST PQC Standby Catalog."""

from pathlib import Path
from core import pqc_catalog


def test_catalog_loads_and_reports_standby():
    report = pqc_catalog.build_repo_announcement("config/nist_pqc_catalog.json")
    assert report["total_cataloged"] >= 9
    assert "ML-DSA-65" in report["active_in_bunker"]
    assert "ML-KEM-768" in report["active_in_bunker"]
    assert "ML-KEM-1024" in report["standby_for_gateway"]
    assert "SLH-DSA-SHA2-256s" in report["standby_for_gateway"]


def test_upsert_and_sync_preserves_active(tmp_path: Path):
    cat_file = tmp_path / "catalog.json"
    cat = {
        "catalog_version": "test",
        "algorithms": [
            {
                "id": "ML-KEM-768",
                "standard": "FIPS 203",
                "family": "ML-KEM",
                "role": "key_encapsulation",
                "security_category": 3,
                "status": "ACTIVE",
            }
        ],
    }
    pqc_catalog.save_catalog(cat, cat_file)

    loaded = pqc_catalog.load_catalog(cat_file)
    pqc_catalog.sync_from_external_feed(
        loaded,
        [
            {
                "id": "ML-KEM-768",
                "standard": "FIPS 203",
                "family": "ML-KEM",
                "role": "key_encapsulation",
                "security_category": 3,
                "status": "STANDBY",
            },
            {
                "id": "ML-DSA-87",
                "standard": "FIPS 204",
                "family": "ML-DSA",
                "role": "digital_signature",
                "security_category": 5,
            },
        ],
    )
    pqc_catalog.save_catalog(loaded, cat_file)
    report = pqc_catalog.build_repo_announcement(cat_file)
    assert "ML-KEM-768" in report["active_in_bunker"]
    assert "ML-DSA-87" in report["standby_for_gateway"]
