# EFT-IE8 — Análisis de código y seguridad (escaneo de secretos)

Documenta las herramientas de seguridad integradas al pipeline, con foco en el
**escaneo de secretos** (EFT — IE8).

## 1. Herramientas de seguridad en el pipeline

| Herramienta | Tipo | Dónde |
| --- | --- | --- |
| **gitleaks** | Escaneo de secretos | job `security` (action `gitleaks/gitleaks-action@v2`) |
| **Snyk** | Análisis de dependencias (SCA) | job `security` (CLI) |
| **pip-audit** | CVEs en dependencias (gate) | `audit/run_audit.sh` |
| **bandit** | SAST del código Python (informativo) | `audit/run_audit.sh` |
| **SonarCloud** | Análisis estático + Quality Gate | job `sonar` |
| **Dependabot** | Alertas de dependencias (nativo de GitHub) | `.github/dependabot.yml` |

## 2. Escaneo de secretos con gitleaks

El job `security` ejecuta `gitleaks` para detectar secretos filtrados (tokens,
claves, contraseñas) en el código y el historial git. Si encuentra uno, **falla
el job** y bloquea el despliegue (el `deploy` depende de `security`).

Configuración en `.gitleaks.toml` (extiende las reglas por defecto).

## 3. Secretos intencionales del CTF (transparencia)

La app es un laboratorio educativo con secretos de **demo**:

- `app/config.py`: las tres flags de los retos (`FLAG{...}`) y la credencial
  `ADMIN_PASSWORD` del usuario administrador del reto SQLi.

No son secretos reales a proteger: son el objeto de aprendizaje. Para que
gitleaks no los reporte como fugas (y así el escaneo refleje los secretos
reales), `.gitleaks.toml` excluye `app/config.py` vía el `allowlist`.

Esta decisión queda documentada explícitamente (no se ocultan los hallazgos, se
justifican y se acotan), igual que se hizo con SonarCloud en
`docs/EV3-IE5-compliance.md`.

Los secretos **reales** del despliegue viven solo en GitHub Secrets
(`SNYK_TOKEN`, `SONAR_TOKEN`, `TS_OAUTH_CLIENT_ID`, `TS_OAUTH_SECRET`,
`KUBECONFIG_B64`) y nunca en el repositorio.

## 4. Gate de seguridad

El pipeline interrumpe el despliegue ante problemas de seguridad/calidad:

| Control | Mecanismo |
| --- | --- |
| Secretos | gitleaks falla si detecta uno |
| Dependencias | Snyk `--severity-threshold=high` + `pip-audit` (gate) |
| Calidad | SonarCloud Quality Gate |

`deploy` exige `needs: [..., security, ...]`, por lo que un fallo en seguridad
bloquea el despliegue a producción.
