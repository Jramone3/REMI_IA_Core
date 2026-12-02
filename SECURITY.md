# Security Policy & Cryptographic Verification

## Supported Versions

| Version | Status | Verification |
| :--- | :--- | :--- |
| `v1.1.x` | Supported (Active) | GPG Signed (`7A477C199278F7F9`) |
| `v1.0.x` | Security Fixes Only | GPG Signed (`7A477C199278F7F9`) |

## Cryptographic Identity & Supply-Chain Integrity

All official Git commits, release tags, and `SHA256SUMS.asc` manifests across the REMI ecosystem (`REMI_IA_Core`, `REMI_Enterprise_Clean`, and `REMI_Enterprise_Suite`) are cryptographically signed using the **REMI Bunker System** master key:

- **Signer Identity:** `REMI Bunker System (Core Security & Auditing Identity) <remi.bunker.sys@proton.me>`
- **Key ID:** `7A477C199278F7F9`
- **Fingerprint:** `8A36 1E6E 1ACA 4077 898B 9B5A 7A47 7C19 9278 F7F9`
- **Public Key File:** [`REMI_BUNKER_PUBLIC_KEY.asc`](./REMI_BUNKER_PUBLIC_KEY.asc)

### Verifying a Release Locally

```bash
gpg --import REMI_BUNKER_PUBLIC_KEY.asc
gpg --verify SHA256SUMS.asc
sha256sum -c SHA256SUMS.asc --ignore-missing
```
# Reporting a Vulnerability

If you discover a security vulnerability, dependency exposure, or supply-chain integrity issue:

- Do not open a public GitHub issue with exploit details.
- Send an encrypted or plain report to remi.bunker.sys@proton.me (you may encrypt using public key 7A477C199278F7F9).
- Include affected repository, tag/commit hash, reproduction steps, and impact assessment.
- Initial acknowledgment is provided within 72 hours, followed by a coordinated patch and GPG-signed advisory release.

## Network Binding & API Authentication (`server.py` vs. Docker)

- **Local execution (`python3 server.py`):** Binds by default to `127.0.0.1:5000` (`REMI_HOST` / `REMI_PORT`) so the API is not exposed to external network interfaces unless explicitly configured.
- **Container execution (`Dockerfile`):** Binds Uvicorn to `0.0.0.0:5000` as required for container port mapping.
- **Production / Network-Exposed Deployments:** Always set `REMI_API_KEY` in the environment. When `REMI_API_KEY` is configured, `POST /api/remi` enforces constant-time verification (`hmac.compare_digest`) via the `X-REMI-Token` HTTP header and rejects unauthenticated requests with `401 Unauthorized`.
