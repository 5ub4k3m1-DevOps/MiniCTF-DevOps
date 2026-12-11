# IE4 — Arquitectura y documentación (EP3)

Documento integrador de la **Evaluación Parcial 3**. Describe cómo el
microservicio Mini CTF pasa de código a **producción en Kubernetes en la nube**,
con **observabilidad**, **compliance** y un **pipeline que actúa como gate**.

> Microservicio base heredado de EP2 (FastAPI con 3 retos educativos: SQLi, SSTI,
> XSS). EP3 agrega todo lo de DevOps alrededor. Ver también `README.md`.

---

## 1. Vista general de la arquitectura

```mermaid
flowchart LR
    dev["Desarrollador"] -->|"git push / PR"| gh["GitHub<br/>repo + Actions"]
    gh -->|"build + push"| ghcr[("ghcr.io<br/>imagen mini-ctf")]
    gh -->|"Tailscale + kubectl"| k3s

    subgraph EC2["EC2 t2.medium · Debian · Tailscale"]
      subgraph k3s["k3s — namespace mini-ctf"]
        app["mini-ctf<br/>FastAPI :8080"]
        prom["Prometheus"]
        graf["Grafana<br/>NodePort :30030"]
        pg["Pushgateway"]
      end
    end

    ghcr -.->|"pull imagen por SHA"| app
    app -->|"expone /metrics"| prom
    pg --> prom
    prom --> graf

    evaluador["Evaluador / Usuario"] -->|"Tailscale :30080"| app
    evaluador -->|"Tailscale :30030"| graf
```

**Idea clave:** el runner de GitHub Actions no tiene acceso público al clúster;
entra a la red privada **Tailscale** con una identidad `tag:ci` y desde ahí aplica
los manifiestos con `kubectl`. Nada del clúster queda expuesto a internet.

---

## 2. Componentes

| Componente | Tecnología | Rol | Archivos |
| --- | --- | --- | --- |
| Microservicio | FastAPI (Python 3.12) | App + 3 retos CTF + `/health` + `/metrics` | `app/` |
| Observabilidad | prometheus-fastapi-instrumentator, logs JSON | Métricas y logs estructurados | `app/observability.py` |
| Imagen | Docker multi-stage | Artefacto desplegable | `Dockerfile` |
| Registro | GitHub Container Registry | Guarda la imagen por SHA y `latest` | `ghcr.io/5ub4k3m1-devops/mini-ctf` |
| Orquestación | k3s (single-node) | Ejecuta la app y el stack de observabilidad | `k8s/` |
| Métricas | Prometheus | Scrapea `/metrics` cada 10s | `k8s/20-prometheus.yaml` |
| Dashboard | Grafana | Visualiza 5 métricas | `k8s/30-grafana.yaml`, `monitoring/grafana/dashboards/mini-ctf.json` |
| Push de métricas de job | Pushgateway | Recibe métricas efímeras del pipeline | `k8s/40-pushgateway.yaml` |
| Red privada | Tailscale | Conecta el runner con el clúster | job `deploy` |
| CI/CD | GitHub Actions | test → build → security → sonar → deploy | `.github/workflows/pipeline.yml` |
| Calidad | SonarCloud | Análisis estático + Quality Gate | `sonar-project.properties` |
| Auditoría | pip-audit + bandit | Supply chain + SAST | `audit/` |

---

## 3. Flujo CI/CD (pipeline)

```mermaid
flowchart TD
    trig["Evento:<br/>push a main · PR a main"] --> test

    test["test<br/>pytest + cobertura ≥ 70%"]
    test --> build["build<br/>imagen → ghcr (push solo en main)"]
    test --> security["security<br/>Snyk + pip-audit + bandit"]
    test --> sonar["sonar<br/>SonarCloud Quality Gate"]

    build --> deploy
    security --> deploy
    test --> deploy

    deploy["🚀 deploy a k3s<br/>solo push a main<br/>needs: test, build, security<br/>environment: production (aprobación)"]
    deploy -->|"Tailscale + kubectl"| cluster[("k3s en EC2")]

    sonar -.->|"gate vía branch protection: bloquea el merge, no el deploy"| trig
```

### Gates que frenan el pipeline (ver `docs/EV3-IE6-pipeline-gate.md`)

| Gate | Mecanismo | Qué bloquea |
| --- | --- | --- |
| Pruebas | `pytest --cov-fail-under=70` | Si un test falla o baja la cobertura, no hay build/deploy |
| Seguridad | Snyk `--severity-threshold=high` + `pip-audit` | Vulnerabilidades altas en dependencias |
| Calidad | SonarCloud `qualitygate.wait=true` + branch protection | Quality Gate rojo bloquea el merge del PR |
| Despliegue | `environment: production` + required reviewer | El deploy espera aprobación manual |
| Rama | Branch protection en `main` | Prohíbe push directo; exige PR + checks verdes |

### Encadenamiento de jobs

- `build`, `security`, `sonar` dependen de `test` → si los tests fallan, nada sigue.
- `deploy` depende de `test + build + security` **y** solo corre en push a `main`.
- `sonar` **no** bloquea el deploy; bloquea el **merge** vía branch protection
  (es el flujo natural de SonarCloud para decorar PRs).

---

## 4. Infraestructura de ejecución (IE2)

- **EC2 t2.medium** (2 vCPU / 4 GB, Debian) con **Tailscale**.
- **k3s** de un solo nodo; todo vive en el namespace `mini-ctf`.
- El runner se une a la tailnet como `tag:ci` (OAuth) y aplica `k8s/` con
  `kubectl`; el `server:` del kubeconfig apunta a la **IP de Tailscale** de la EC2.
- La imagen se fija **por SHA** (`kubectl set image ...:$GITHUB_SHA`) para
  trazabilidad y rollback.

Detalle de setup en `k8s/README.md`.

---

## 5. Observabilidad (IE1 + IE3)

- **Métricas:** la app expone `/metrics` (formato Prometheus) vía
  `prometheus-fastapi-instrumentator`. Prometheus las scrapea cada 10s.
- **Logs:** cada petición se registra en **JSON** a stdout
  (`método, ruta, status, duración, cliente`) → legible con `kubectl logs`.
- **Dashboard (5 métricas)** en Grafana, accesible en
  `http://<IP-tailscale>:30030`:

| Panel | Métrica | Cubre |
| --- | --- | --- |
| Peticiones por segundo | `rate(http_requests_total)` | Uso |
| Latencia p95 | `histogram_quantile(0.95, http_request_duration_seconds)` | Rendimiento |
| Errores 5xx | `rate(http_requests_total{status=~"5.."})` | Errores |
| Memoria residente | `process_resident_memory_bytes` | Recursos |
| Uso de CPU | `rate(process_cpu_seconds_total)` | Recursos |

---

## 6. Seguridad y compliance (IE5)

Tres capas, detalladas en `docs/EV3-IE5-compliance.md`:

1. **SonarCloud** — análisis estático + Quality Gate en el pipeline.
2. **Branch protection** en `main` — PR obligatorio + checks requeridos.
3. **Auditoría** `audit/run_audit.sh` — `pip-audit` (gate de dependencias) +
   `bandit` (SAST informativo), el mismo script en local y en CI.

> Las vulnerabilidades del CTF (SQLi/SSTI/XSS) son **intencionales**; se
> documentan y se acotan en Sonar en vez de ocultarlas (transparencia).

---

## 7. Cómo ejecutar

### Local (stack completo con Docker Compose)

```bash
docker compose up -d --build
# App http://localhost:8080 · Prometheus :9090 · Grafana :3000 · Pushgateway :9091
```

### Auditoría de compliance

```bash
pip install -r audit/requirements-audit.txt
bash audit/run_audit.sh
```

### En el clúster (lo hace el pipeline; manual opcional)

```bash
kubectl apply -f k8s/
kubectl -n mini-ctf get pods,svc
# App  http://<IP-tailscale>:30080   ·   Grafana http://<IP-tailscale>:30030
```

---

## 8. Trazabilidad de indicadores (IE1–IE6)

| IE | Indicador | Implementación | Evidencia / archivos |
| --- | --- | --- | --- |
| **IE1** | Monitoreo (métricas + logs) | `/metrics` Prometheus + logs JSON + Prometheus scrape | `app/observability.py`, `k8s/20-prometheus.yaml` |
| **IE2** | Kubernetes en la nube | k3s en EC2 vía Tailscale, deploy por SHA | `k8s/`, job `deploy`, `k8s/README.md` |
| **IE3** | Dashboard (≥4 métricas) | Grafana provisionado, 5 paneles | `monitoring/grafana/dashboards/mini-ctf.json`, `k8s/30-grafana.yaml` |
| **IE4** | Documentación + diagramas | Este documento + README | `docs/EV3-IE4-arquitectura.md`, `README.md` |
| **IE5** | Compliance | SonarCloud + branch protection + auditoría | `sonar-project.properties`, `audit/`, `docs/EV3-IE5-compliance.md` |
| **IE6** | Pipeline como gate | Gates automáticos + aprobación manual + demo | `.github/workflows/pipeline.yml`, `docs/EV3-IE6-pipeline-gate.md` |

---

## 9. Mapa de documentos

- `README.md` — microservicio, Dockerfile, tests, declaración de IA, reflexión.
- `docs/EV3-IE4-arquitectura.md` — **este documento** (arquitectura general + diagramas).
- `docs/EV3-IE5-compliance.md` — SonarCloud, branch protection y auditoría.
- `docs/EV3-IE6-pipeline-gate.md` — gates del pipeline y demostración.
- `k8s/README.md` — despliegue en k3s (Tailscale, kubeconfig, secrets).
- `monitoring/README.md` — stack de observabilidad en local.
