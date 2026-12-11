# EFT-IE13 — Pruebas de aceptación y control de despliegue

Documenta las pruebas de aceptación que deben pasar antes del despliegue a
producción y las políticas que exigen revisión/aprobación para desplegar
(EFT — IE13).

## 1. Pruebas de aceptación

Validan la aplicación **empaquetada y ejecutada como contenedor** (caja negra,
solo HTTP), no el código fuente. Son un gate adicional al de pruebas unitarias:
si fallan, el artefacto no se despliega.

| Archivo | Rol |
| --- | --- |
| `tests/acceptance/test_acceptance.py` | Suite de aceptación (marcada `@pytest.mark.acceptance`) |
| `.github/workflows/pipeline.yml` | Job `acceptance` (build imagen → levantar contenedor → correr suite) |
| `pytest.ini` | Registro del marker `acceptance` |

### Los 6 casos de aceptación

| Caso | Qué valida |
| --- | --- |
| `test_health_ok` | `/health` responde `200` con `{"status":"ok"}` |
| `test_index_sirve_ui` | `/` sirve la vista (200) |
| `test_sqli_aceptacion` | El reto SQLi se resuelve con inyección (flag) |
| `test_ssti_aceptacion` | El reto SSTI se resuelve con `{{ config.SECRET_FLAG }}` |
| `test_xss_aceptacion` | El reto XSS se resuelve con `<script>` |
| `test_metrics_expuestas` | `/metrics` expone `http_requests_total` |

Usan `httpx` contra `APP_URL` (default `http://localhost:8080`). Son pruebas de
**criterios de aceptación**: cada reto debe ser resoluble y el servicio debe
estar sano y observable.

## 2. Cómo entra en el pipeline

```mermaid
flowchart TD
    test["test: unitarias (excluye acceptance)"] --> acceptance
    acceptance["acceptance: docker build + run + pytest -m acceptance"] --> deploy
    build --> deploy
    security --> deploy
    test --> deploy
```

- El job `test` corre `pytest -m "not acceptance"` (unitarias + cobertura).
- El job `acceptance` construye la imagen con el **mismo `Dockerfile`** del
  deploy, levanta el contenedor y corre `pytest -m acceptance --no-cov`.
- El job `deploy` exige `needs: [test, build, security, acceptance]`: no se
  despliega si la aceptación falla.

## 3. Política de revisión/aprobación (también IE13)

El despliegue a producción requiere revisión humana, no solo checks automáticos:

- `environment: production` en el job `deploy` con **Required reviewers**.
- Rama `main` protegida: **Pull Request obligatorio** + status checks en verde.

Configuración: Settings → Environments → `production` → Required reviewers.
Ver también `docs/EV3-IE6-pipeline-gate.md`.

## 4. Ejecución local

```bash
# Unitarias (sin aceptación)
.venv/bin/pytest -m "not acceptance"

# Aceptación contra un contenedor local
docker build -t mini-ctf:acceptance .
docker run -d --name mini-ctf-acceptance -p 8080:8080 mini-ctf:acceptance
APP_URL=http://localhost:8080 .venv/bin/pytest -m acceptance --no-cov
docker rm -f mini-ctf-acceptance
```
