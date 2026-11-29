import json
import pytest
from candidatos_memoria import GestorMemoriaCandidatos


def test_flujo_candidato_a_curada_e_incremento_version(tmp_path):
    gestor = GestorMemoriaCandidatos(memoria_dir=tmp_path)
    cand = gestor.registrar_candidato(
        origen="127.0.0.1:8787/exchange",
        contexto="Validación de flujo controlado",
        respuesta="Texto inerte de prueba; echo hola no se ejecuta.",
    )
    assert cand["estado"] == "pendiente"
    assert cand["aprobacion"] is None
    assert cand["version"] == 1

    aprobado = gestor.aprobar_candidato(cand["id"], actor="ramon")
    assert aprobado["estado"] == "aprobado"
    assert aprobado["version"] == 2
    assert aprobado["aprobacion"]["actor"] == "ramon"
    assert gestor.ruta_curada.exists()


def test_rechazo_no_incorpora_a_curada(tmp_path):
    gestor = GestorMemoriaCandidatos(memoria_dir=tmp_path)
    cand = gestor.registrar_candidato(
        origen="peer-test",
        contexto="Prueba rechazo",
        respuesta="Propuesta descartada",
    )
    res = gestor.rechazar_candidato(cand["id"], actor="ramon", retirar=False)
    assert res is not None
    assert res["estado"] == "rechazado"
    assert not gestor.ruta_curada.exists()


def test_bloquea_hash_alterado_y_filtra_secretos(tmp_path):
    gestor = GestorMemoriaCandidatos(memoria_dir=tmp_path)
    cand = gestor.registrar_candidato(
        origen="api.test",
        contexto="Token sk-1234567890abcdef",
        respuesta="Clave AIzaSyDummyKey1234567890123456",
    )
    assert "sk-" not in cand["contexto"]
    assert "AIza" not in cand["respuesta"]

    data = json.loads(gestor.ruta_candidatos.read_text(encoding="utf-8"))
    data[0]["respuesta"] = "Alterado sin actualizar hash"
    gestor.ruta_candidatos.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError, match="sha256"):
        gestor.aprobar_candidato(cand["id"])
