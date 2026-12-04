from modules.orbital_gateway.vision_global_engine import (
    compile_vision_global_matrix,
    fetch_vision_global_telemetry,
)


def test_vision_global_forced_offline(monkeypatch):
    monkeypatch.setenv("REMI_VISION_GLOBAL_OFFLINE", "1")
    data = fetch_vision_global_telemetry(min_magnitude=4.5)
    assert data["module"] == "Remi_IA_vision_global"
    assert data["status"] == "AIRGAPPED_SNAPSHOT"
    assert data["seismic"]["event_count"] == 0

    matrix = compile_vision_global_matrix(min_magnitude=4.5)
    assert "REMI_IA_VISION_GLOBAL TELEMETRY MATRIX" in matrix
    assert "AIRGAPPED_SNAPSHOT" in matrix
