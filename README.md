# REMI_IA_Core: Sovereign Digital Persona & Multi-Pillar Perception Framework

[![CI Suite](https://github.com/Jramone3/REMI_IA_Core/actions/workflows/ci-core.yml/badge.svg)](https://github.com/Jramone3/REMI_IA_Core/actions/workflows/ci-core.yml) [![Supply-Chain SBOM](https://github.com/Jramone3/REMI_IA_Core/actions/workflows/sbom-supply-chain.yml/badge.svg)](https://github.com/Jramone3/REMI_IA_Core/actions/workflows/sbom-supply-chain.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)


**REMI** (*Resilient Entity & Modular Intelligence*) es el núcleo modular de inteligencia artificial y percepción en tiempo real de **Jramonrivasg** (`Jramone3`). Combina orquestación de modelos, herramientas bajo demanda, recuperación de contexto RAG, supervisión de servicio y una matriz de percepción orbital y espacial.

Dentro del ecosistema de repositorios, **REMI_IA_Core** concentra el núcleo modular, el orquestador y los módulos de percepción, mientras que `REMI_Enterprise_Suite` (`Jramone3/REMI_Enterprise_Suite`) y `REMI_Enterprise_Clean` (`Jramone3/REMI_Enterprise_Clean`) agrupan las variantes orientadas a despliegue empresarial y limpieza de flujos.

---

## Arquitectura del Sistema

* **Núcleo y supervisión (`server.py`, `systemd`):** API en FastAPI (por defecto en `127.0.0.1:5000`), gestión de servicio vía `remi.service` / `remi-mcp.service` y enrutamiento de motores de inferencia.
* **Matriz de percepción (`modules/orbital_gateway/`):**
  1. `telemetry_engine.py`: Seguimiento orbital en vivo y parámetros de radiación solar para la Estación Espacial Internacional (ISS).
  2. `earth_observer.py`: Evaluación meteorológica y baseline atmosférico.
  3. `webcam_observer.py`: Gestión de nodos visuales públicos y canales autorizados.
  4. `starlink_engine.py`: Rastreo de constelaciones en órbita baja (LEO) mediante registros abiertos de CelesTrak.
  5. `abae_engine.py`: Monitoreo de activos satelitales de la Agencia Bolivariana para Actividades Espaciales (ABAE).
* **Herramientas y recuperación (`tools_ondemand/`, `rea_analyze`, `tool_rag_search`):** Módulos bajo demanda para red, navegador, memoria y orquestación, junto con análisis especializado (`rea_analyze`) y búsqueda documental en modo de solo lectura con coincidencia léxica e inyección automática de contexto RAG.
* **Memoria y curación:** Separación entre candidatos de memoria y memoria curada (`curada.json`), protegida mediante aprobación explícita.

---

## Seguridad y Límites Operativos

* **Redacción de datos sensibles:** Sanitización mediante `tool_redact` para evitar la exposición de credenciales, tokens o datos privados.
* **Control de ejecución:** Ejecución de comandos (`[EXEC]`) condicionada a autenticación por cabecera (`X-REMI-Token`) y desactivada por defecto (`REMI_ENABLE_SHELL_EXEC=false`) salvo habilitación explícita con lista blanca.
* **Escritura protegida:** Las actualizaciones sobre memoria curada requieren confirmación explícita del operador.

---

## Instalación, Ejecución y Pruebas

```bash
pip install -r requirements.txt
cp .env.example .env

```
### Variables de entorno principales
- REMI_HOST / REMI_PORT: host y puerto de server.py (por defecto 127.0.0.1 y 5000).

- REMI_API_KEY: token verificado contra X-REMI-Token para habilitar [EXEC].

- REMI_ENABLE_SHELL_EXEC: mantener en false salvo diagnóstico explícito con lista blanca.

- REMI_ADMIN_PIN: PIN requerido para acceder a funciones administrativas.

- REMI_ISSUER_NAME, REMI_ISSUER_RIF, REMI_ISSUER_ADDRESS, REMI_OFFICIAL_WALLET, REMI_GAS_WALLET, REMI_CHAIN_LABEL: parámetros de emisor y billeteras cargados desde el entorno.

### Arranque y verificación

```bash
# Iniciar servidor API
python3 server.py

# Diagnóstico de la matriz orbital
python3 modules/orbital_gateway/verify_orbital.py

# Ejecutar suite de pruebas unitarias
PYTHONPATH=. pytest -q

```
---

## Criptografía Post-Cuántica (PQC Bunker)

El módulo `core/pqc_bunker.py` incorpora soporte *offline* y *air-gapped* basado en estándares NIST:

- **Firma y verificación de artefactos/SBOM:** **ML-DSA-65 (FIPS 204)** mediante `sign_file`, `verify_file`, `sign_bytes` y `verify_bytes`.
- **Encapsulamiento de claves:** **ML-KEM-768 (FIPS 203)** mediante `generate_kem_keypair`, `encapsulate_secret` y `decapsulate_secret`.
- **Firma híbrida del SBOM:** Complementa la firma GPG existente (`sbom/remi-ia-core-sbom.cdx.json.asc`) con `sbom/remi-ia-core-sbom.cdx.json.mldsa65.sig` y la clave pública `REMI_BUNKER_PQC_PUBLIC_KEY.bin`, verificables mediante `./scripts/verify_airgapped_bundle.sh`. La semilla privada se mantiene fuera del repositorio en `~/remi-pqc-keys/mldsa65.seed`.

---

## Licencia y Contribución

Este repositorio incluye su archivo LICENSE en la raíz. Para proponer cambios, abre una rama corta desde main, ejecuta PYTHONPATH=. pytest -q para verificar las pruebas y envía un pull request.

Arquitecto y mantenedor: Jramonrivasg (Jramone3) · Nodo: ramon-desktop (Aragua, Venezuela).
