# Technical Roadmap & Milestones

This roadmap outlines the engineering milestones for the **REMI Sovereign Local-First Multi-Agent Ecosystem** (`REMI_IA_Core`, `REMI_Enterprise_Clean`, `REMI_Enterprise_Suite`), aligned with open-source supply-chain hardening and low-resource hardware reproducibility (`NLnet CodeSupply_Fund 2026-11-0db`).

## Milestone 1: Cryptographic Supply-Chain & Release Reproducibility (Completed)
- **Deliverables:**
  - Global GPG commit and tag signing (`7A477C199278F7F9`) across all three ecosystem repositories.
  - Published GPG-signed tarballs and `SHA256SUMS.asc` manifests (`v1.0.0` / `v1.1.0`).
  - Public signing key (`REMI_BUNKER_PUBLIC_KEY.asc`) and `SECURITY.md` verification protocol.
  - Automated CI gate enforcing >=74% unit test coverage (`79.27%` achieved on `REMI_Enterprise_Clean`).

## Milestone 2: Deterministic Offline Packaging, CycloneDX SBOM Milestone 2: Deterministic Offline Packaging, CycloneDX SBOM Milestone 2: Deterministic Offline Packaging & Container Hardening (In Progress) Container Hardening (SBOM + Air-Gapped Verifier Completed) Container Hardening (SBOM + Air-Gapped Verifier Completed)
- **Deliverables:**
  - Reproducible multi-stage container builds (`devops_config/Dockerfile`) with pinned digests and SBOM generation in CycloneDX/SPDX format.
  - Zero-network air-gapped bootstrap script bundling local Ollama model weights (`remi:3b` / `qwen2.5:3b`) and SQLite/MongoDB initialization.

## Milestone 3: Legacy Hardware Profiling & Expanded Test Coverage (>85%)
- **Deliverables:**
  - Automated memory/CPU telemetry benchmarks on constrained x86_64 Linux nodes (<=8 GB RAM, CPU-only inference).
  - Expanded integration test suite covering `app_core` orchestrator routes, MCP Bunker bridges, and offline fallback resilience.

## Milestone 4: Modular SDK Documentation & Community Onboarding
- **Deliverables:**
  - Bilingual (English / Spanish) developer quickstart guides, architecture diagrams, and OpenAPI specifications.
  - Reference deployment templates for independent researchers, civic infrastructure, and local-first AI practitioners.
