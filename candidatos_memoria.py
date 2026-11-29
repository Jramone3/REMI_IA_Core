from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SECRET_REGEXES = [
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{12,}\b"),
    re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._-]{12,}"),
]


def redactar_secretos(texto: str) -> str:
    limpio = str(texto)
    for patron in SECRET_REGEXES:
        limpio = patron.sub(lambda m: f"{m.group(1)}[REDACTED]" if m.lastindex else "[REDACTED]", limpio)
    return limpio


def calcular_hash_canonico(registro: dict[str, Any]) -> str:
    base = {
        "id": registro["id"],
        "origen": registro["origen"],
        "fecha": registro["fecha"],
        "contexto": registro["contexto"],
        "respuesta": registro["respuesta"],
        "version": registro["version"],
    }
    canonico = json.dumps(base, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonico).hexdigest()


def _escritura_atomica(ruta: Path, datos: Any) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    contenido = json.dumps(datos, ensure_ascii=False, indent=2) + "\n"
    tmp_path = ruta.parent / f".{ruta.name}.{os.getpid()}.tmp"
    tmp_path.write_text(contenido, encoding="utf-8")
    os.replace(tmp_path, ruta)


def _cargar_lista_json(ruta: Path) -> list[dict[str, Any]]:
    if not ruta.exists():
        return []
    raw = json.loads(ruta.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"El archivo {ruta.name} debe contener una lista JSON")
    return raw


def validar_candidato(candidato: dict[str, Any]) -> None:
    requeridos = {
        "id",
        "origen",
        "fecha",
        "contexto",
        "respuesta",
        "estado",
        "aprobacion",
        "hash",
        "version",
    }
    faltantes = requeridos - set(candidato.keys())
    if faltantes:
        raise ValueError(f"Faltan campos requeridos: {sorted(faltantes)}")
    if not isinstance(candidato["version"], int) or candidato["version"] < 1:
        raise ValueError("version debe ser un entero mayor o igual a 1")
    hash_esperado = calcular_hash_canonico(candidato)
    if candidato["hash"] != hash_esperado:
        raise ValueError("El hash sha256 no coincide con el contenido canónico")


class GestorMemoriaCandidatos:
    def __init__(self, memoria_dir: str | Path | None = None) -> None:
        base_repo = Path(__file__).resolve().parent
        self.memoria_dir = Path(memoria_dir) if memoria_dir else (base_repo / "memoria")
        self.ruta_candidatos = self.memoria_dir / "candidatos.json"
        self.ruta_curada = self.memoria_dir / "curada.json"

    def registrar_candidato(
        self,
        origen: str,
        contexto: str,
        respuesta: str,
        version: int = 1,
    ) -> dict[str, Any]:
        registro: dict[str, Any] = {
            "id": str(uuid.uuid4()),
            "origen": redactar_secretos(str(origen)),
            "fecha": datetime.now(timezone.utc).isoformat(),
            "contexto": redactar_secretos(str(contexto)),
            "respuesta": redactar_secretos(str(respuesta)),
            "estado": "pendiente",
            "aprobacion": None,
            "hash": "",
            "version": int(version),
        }
        registro["hash"] = calcular_hash_canonico(registro)
        validar_candidato(registro)

        candidatos = _cargar_lista_json(self.ruta_candidatos)
        candidatos.append(registro)
        _escritura_atomica(self.ruta_candidatos, candidatos)
        return registro

    def aprobar_candidato(self, candidato_id: str, actor: str = "ramon") -> dict[str, Any]:
        candidatos = _cargar_lista_json(self.ruta_candidatos)
        curada = _cargar_lista_json(self.ruta_curada)

        objetivo: dict[str, Any] | None = None
        for item in candidatos:
            if item.get("id") == candidato_id:
                objetivo = item
                break

        if objetivo is None:
            raise KeyError(f"No se encontró candidato con id={candidato_id}")

        validar_candidato(objetivo)
        if objetivo.get("estado") != "pendiente" or objetivo.get("aprobacion") is not None:
            raise ValueError("Solo se pueden aprobar candidatos con estado='pendiente' y aprobacion=None")

        fecha_aprobacion = datetime.now(timezone.utc).isoformat()
        objetivo["estado"] = "aprobado"
        objetivo["aprobacion"] = {"actor": actor, "fecha": fecha_aprobacion}

        entrada_curada = {
            "id": objetivo["id"],
            "origen": objetivo["origen"],
            "fecha_candidato": objetivo["fecha"],
            "contexto": objetivo["contexto"],
            "respuesta": objetivo["respuesta"],
            "estado": "aprobado",
            "aprobacion": objetivo["aprobacion"],
            "hash": objetivo["hash"],
            "version": objetivo["version"] + 1,
        }
        curada.append(entrada_curada)

        _escritura_atomica(self.ruta_candidatos, candidatos)
        _escritura_atomica(self.ruta_curada, curada)
        return entrada_curada

    def rechazar_candidato(self, candidato_id: str, actor: str = "ramon", retirar: bool = False) -> dict[str, Any] | None:
        candidatos = _cargar_lista_json(self.ruta_candidatos)
        restantes: list[dict[str, Any]] = []
        rechazado: dict[str, Any] | None = None

        for item in candidatos:
            if item.get("id") == candidato_id:
                validar_candidato(item)
                item["estado"] = "rechazado"
                item["aprobacion"] = {
                    "actor": actor,
                    "fecha": datetime.now(timezone.utc).isoformat(),
                    "decision": "rechazado",
                }
                rechazado = item
                if not retirar:
                    restantes.append(item)
            else:
                restantes.append(item)

        if rechazado is None:
            raise KeyError(f"No se encontró candidato con id={candidato_id}")

        _escritura_atomica(self.ruta_candidatos, restantes)
        return None if retirar else rechazado
