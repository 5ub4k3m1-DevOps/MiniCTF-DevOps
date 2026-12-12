# Mini plataforma CTF

Pequeña plataforma con 3 desafios ctfs para usarse de demostracion en la asignatura de `Ingenieria en DevOps`

---

## EP3 — DevOps avanzado (observabilidad, Kubernetes y compliance)

La **Evaluación Parcial 3** extiende este microservicio con todo el entorno
DevOps alrededor: lo lleva a **producción en Kubernetes (k3s) en la nube** con
**observabilidad**, **compliance** y un **pipeline que actúa como gate de
calidad**.

```mermaid
flowchart LR
    dev["Desarrollador"] -->|"git push / PR"| gh["GitHub<br/>Actions"]
    gh -->|"build+push"| ghcr[("ghcr.io")]
    gh -->|"Tailscale + kubectl"| k3s
    subgraph EC2["EC2 · Tailscale"]
      subgraph k3s["k3s (mini-ctf)"]
        app["FastAPI :8080"]
        prom["Prometheus"] --> graf["Grafana :30030"]
      end
    end
    ghcr -.->|"pull por SHA"| app
    app -->|"/metrics"| prom
```

**Documentación EP3** (arquitectura, diagramas y detalle por indicador):

- [`docs/EV3-IE4-arquitectura.md`](docs/EV3-IE4-arquitectura.md) — arquitectura general + diagramas + trazabilidad.
- [`docs/EV3-IE5-compliance.md`](docs/EV3-IE5-compliance.md) — SonarCloud, branch protection y auditoría.
- [`docs/EV3-IE6-pipeline-gate.md`](docs/EV3-IE6-pipeline-gate.md) — gates del pipeline y demostración.
- [`k8s/README.md`](k8s/README.md) — despliegue en k3s (Tailscale, kubeconfig, secrets).
- [`monitoring/README.md`](monitoring/README.md) — stack de observabilidad en local.

**Trazabilidad de indicadores:**

| IE | Indicador | Evidencia / archivos |
| --- | --- | --- |
| IE1 | Monitoreo (métricas + logs) | `app/observability.py`, `k8s/20-prometheus.yaml` |
| IE2 | Kubernetes en la nube | `k8s/`, job `deploy`, `k8s/README.md` |
| IE3 | Dashboard (5 métricas) | `monitoring/grafana/dashboards/mini-ctf.json`, `k8s/30-grafana.yaml` |
| IE4 | Documentación + diagramas | `docs/EV3-IE4-arquitectura.md`, `README.md` |
| IE5 | Compliance | `sonar-project.properties`, `audit/`, `docs/EV3-IE5-compliance.md` |
| IE6 | Pipeline como gate | `.github/workflows/pipeline.yml`, `docs/EV3-IE6-pipeline-gate.md` |

---

## EFT — Evaluación Final Transversal

La **Evaluación Final Transversal** completa el ciclo DevOps del microservicio.
Sobre la base de EP3, se añadió: estrategia de **ramificación**, **pruebas de
aceptación** como gate previo al deploy, **Istio** (service mesh) para redes y
métricas, **escaneo de secretos** (gitleaks) y **publicación de imagen en Docker
Hub** además de GHCR.

```mermaid
flowchart LR
    dev["Desarrollador"] -->|"git push / PR"| gh["GitHub<br/>Actions"]
    gh -->|"build+push"| ghcr[("ghcr.io")]
    gh -->|"build+push"| dh[("Docker Hub")]
    gh -->|"Tailscale + kubectl"| k3s
    subgraph EC2["EC2 · Tailscale"]
      subgraph k3s["k3s (mini-ctf)"]
        ing["Istio Ingress<br/>:31168"] --> app["FastAPI :8080<br/>+ sidecar Envoy"]
        prom["Prometheus"] --> graf["Grafana :30030"]
      end
    end
    ghcr -.->|"pull por SHA"| app
    app -->|"/metrics"| prom
```

**Documentación EFT** (detalle por indicador):

- [`docs/EFT-IE1-branching.md`](docs/EFT-IE1-branching.md) — estrategia de ramificación y convenciones (IE1, IE3, IE5).
- [`docs/EFT-IE7-dockerhub.md`](docs/EFT-IE7-dockerhub.md) — publicación de imagen en Docker Hub (IE7).
- [`docs/EFT-IE8-secretos.md`](docs/EFT-IE8-secretos.md) — escaneo de secretos con gitleaks (IE8).
- [`docs/EFT-IE12-istio.md`](docs/EFT-IE12-istio.md) — Istio service mesh (IE12).
- [`docs/EFT-IE13-aceptacion.md`](docs/EFT-IE13-aceptacion.md) — pruebas de aceptación (IE13).

**Trazabilidad de indicadores (EFT):**

| IE | Indicador | Evidencia / archivos |
| --- | --- | --- |
| IE1, IE3, IE5 | Ramificación y convenciones | `docs/EFT-IE1-branching.md`, ramas `main`/`develop`/`feature/*`/`hotfix/*` |
| IE7 | Publicación de imagen | `docs/EFT-IE7-dockerhub.md`, job `build` |
| IE8 | Escaneo de secretos | `.gitleaks.toml`, job `security`, `docs/EFT-IE8-secretos.md` |
| IE12 | Istio (redes y métricas) | `k8s/50-istio.yaml`, `docs/EFT-IE12-istio.md` |
| IE13 | Pruebas de aceptación | `tests/acceptance/`, job `acceptance`, `docs/EFT-IE13-aceptacion.md` |

### Estrategia de ramificación

Modelo **Git Flow simplificado** con dos ramas permanentes y ramas temporales
con prefijo:

| Rama | Tipo | Propósito |
| --- | --- | --- |
| `main` | Permanente | Código estable y desplegable |
| `develop` | Permanente | Integración de las features |
| `feature/*` | Temporal | Nueva funcionalidad (PR a `develop`) |
| `hotfix/*` | Temporal | Corrección urgente (PR a `main`) |

El pipeline dispara en `push` a `main` y `develop`, y en `pull_request` a ambos;
el **deploy** solo ocurre en push a `main`. Detalle: `docs/EFT-IE1-branching.md`.

### Pruebas de aceptación

Suite de caja negra (httpx) que valida el artefacto **empaquetado como
contenedor** antes del deploy. El job `acceptance` construye la imagen, la
ejecuta y corre los casos:

| Caso | Qué valida |
| --- | --- |
| `test_health_ok` | `/health` responde 200 |
| `test_index_sirve_ui` | `/` sirve la vista |
| `test_sqli_aceptacion` | El reto SQLi se resuelve |
| `test_ssti_aceptacion` | El reto SSTI se resuelve |
| `test_xss_aceptacion` | El reto XSS se resuelve |
| `test_metrics_expuestas` | `/metrics` expone métricas |

El `deploy` exige `needs: [test, build, security, acceptance]`. Detalle:
`docs/EFT-IE13-aceptacion.md`.

### Istio (service mesh)

Istio gestiona las **redes** y **métricas** del microservicio:

- **Sidecar Envoy** inyectado en el pod (`sidecar.istio.io/inject: "true"`).
- **Gateway** + **VirtualService** + **DestinationRule** (`k8s/50-istio.yaml`).
- Acceso vía ingress gateway: `http://<IP-tailscale>:31168`.

Detalle: `docs/EFT-IE12-istio.md` y `k8s/README.md`.

### Escaneo de secretos (gitleaks)

El job `security` ejecuta **gitleaks** para detectar secretos filtrados. La
configuración (`.gitleaks.toml`) extiende las reglas por defecto y permite los
secretos intencionales del CTF en `app/config.py`. Detalle:
`docs/EFT-IE8-secretos.md`.

### Publicación de imagen (GHCR + Docker Hub)

El job `build` publica la imagen en dos registros (solo en push a `main` y tras
pasar `test`):

| Registro | Imagen | Uso |
| --- | --- | --- |
| GHCR | `ghcr.io/5ub4k3m1-devops/mini-ctf` | Deploy (k3s pull por SHA) |
| Docker Hub | `<usuario>/mini-ctf` | Publicación (rúbrica) |

Detalle: `docs/EFT-IE7-dockerhub.md`.

> Lo que sigue documenta el **microservicio base y el pipeline inicial (EP2)**. El
> despliegue de EP3 ya **no** es por Docker Compose en el runner, sino a **k3s**
> (ver sección *Despliegue automático* y `k8s/README.md`).

## Dockerfile multi-stage

Imagen Docker creada a partir de una imagen de Debian `python:3.12-slim` usada en dos etapas:

| Etapa | Descripcion |
| ---- | ----------- |
| 1 | Descarga las dependencias necesarias en `/root/.local` |
| 2 | Marca los contenedores, determina el entorno del sistema interno del docker y el usuario que usara, hace un checkeo y expone el puerto 8080 para correr el proyecto. |

Cabe destacar que esta medida no es del todo necesaria cuando se trabaja con python debido a que no hay compilacion de por medio.

## Pruebas unitarias para casos criticos

| Alcance | Test | Condicion |
| ------- | ---- | --------- |
| Servicio | `test_health_ok` | Test de health comun respondiendo a un 200 |
| SQLi | `test_sqli_login_normal_sin_flag` | Test del desafio de sqli para determinar si un login normal no da la flag |
| SQLi | `test_sqli_inyeccion_entrega_flag` | Comprueba que el bypass `' OR '1'='1' --` recupera la fila del admin y entrega la flag |
| SSTI | `test_ssti_extrae_flag` | Verifica que `{{ config.SECRET_FLAG }}` extrae la flag del contexto de la plantilla |
| SSTI | `test_ssti_payload_invalido_devuelve_error` | Una plantilla mal formada devuelve error 400 sin romper el servicio |
| XSS | `test_xss_texto_plano_no_resuelve` | Un texto plano se refleja pero no resuelve el desafío (sin flag) |
| XSS | `test_xss_script_entrega_flag` | Un payload `<script>alert(1)</script>` es detectado y entrega la flag |

## Dependabot activo + Snyk con bloqueo ante fallo de seguridad

Se añadieron ambas dependencias dentro del pipeline principal. A fin de obtener reportes sobre posibles problemas de seguridad en librerias externas.

### SNYK

Snyk bloqueo 4 vulnerabilidades altas relacionadas al micro framework web `starlette`

```yaml
 security:
    name: Analisis de seguridad
    runs-on: ubuntu-latest
    needs: test
    steps:
      - name: Checkout del codigo
        uses: actions/checkout@v4
        with:
          fetch-depth: 0   # gitleaks necesita el historial para el diff del PR

      - name: Escaneo de secretos (gitleaks)
        uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}

      - name: Instalar Snyk CLI
        uses: snyk/actions/setup@master
        env:
          SNYK_TOKEN: ${{ secrets.SNYK_TOKEN }}

      - name: Snyk - analisis de dependencias
        run: snyk test --file=requirements.txt --severity-threshold=high
        env:
          SNYK_TOKEN: ${{ secrets.SNYK_TOKEN }}
```

### Dependabot

```yml
version: 2
updates:
  - package-ecosystem: "pip"      # cambiar según lenguaje (maven, npm...)
    directory: "/"
    schedule:
      interval: "weekly"
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
```

## Parametros de escalabilidad

Se limitaron los recursos utilizados por la maquina a manera tal que se puedan aumentar en caso de que la plataforma aumente de necesidades de recursos.

```yml
 deploy:
      replicas: 1
      resources:
        limits:                     # techo de recursos (evita que un contenedor acapare la maquina)
          cpus: "0.50"
          memory: 256M
        reservations:               # minimo garantizado
          cpus: "0.25"
          memory: 128M
```

## Despliegue automatico

> **Nota EP3:** lo descrito abajo era el despliegue de **EP2** (Docker Compose en
> el propio runner). En **EP3** el despliegue real es a **Kubernetes (k3s)** en una
> EC2 por Tailscale — ver el job `deploy` en `.github/workflows/pipeline.yml`,
> `k8s/README.md` y `docs/EV3-IE4-arquitectura.md`.

El despliegue (EP2) constaba de varios pasos:

1. Si detecta un push, realiza un checkout del codigo
2. Levanta el servicio a traves del `docker-compose`
3. Se corre un script en bash al endpoint `/health` para verificar si esta arriba.
4. Registra el SHA de github para identificar el pipeline
5. Baja el contenedor a traves del `docker-compose`

```yml
  deploy:
    name: Deploy 
    runs-on: ubuntu-latest
    needs: [ test, build, security ]
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    steps:
      - name: Checkout del codigo
        uses: actions/checkout@v4

      - name: Levantar el servicio con Docker Compose
        run: docker compose up -d --build

      - name: Verificacion post-deploy (/health)
        run: | # Toma 10 intentos para probar el servicio, marcando como error si no responde
          for i in $(seq 1 10); do
            if curl --fail --silent http://localhost:8080/health; then
              echo "Servicio saludable"; exit 0
            fi
            echo "Esperando al servicio... ($i)"; sleep 3
          done
          echo "El servicio no respondio a tiempo"; exit 1

      - name: Registrar version desplegada (trazabilidad)
        run: echo "Desplegada imagen ${{ env.IMAGE_NAME }} con SHA ${{ github.sha }}"

      - name: Apagar el entorno
        if: always()
        run: docker compose down
```

## docker-compose

El `docker-compose` llama al contenedor creado a traves del `Dockerfile` y al puerto 8080, probando un health check verificando el estado de subida

```yml
services:
  app:
    build: .
    image: mini-ctf:latest
    container_name: mini-ctf
    ports:
      - "8080:8080"
    environment:
      - CTF_DB_PATH=/app/data/ctf.db
    volumes:
      - ctf-data:/app/data          # persiste la base de datos SQLite
    deploy:
      replicas: 1
      resources:
        limits:                     # techo de recursos (evita que un contenedor acapare la maquina)
          cpus: "0.50"
          memory: 256M
        reservations:               # minimo garantizado
          cpus: "0.25"
          memory: 128M
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')"]
      interval: 30s
      timeout: 3s
      retries: 3
      start_period: 5s
    restart: unless-stopped         # se reinicia solo si el contenedor cae

volumes:
  ctf-data:
```

## Declaracion de uso de IA

La IA fue usada dentro del proyecto en los siguientes aspectos:

- **Esqueleto principal de `pipeline.yml`**: Se uso para identificar la principal estructura que tendria el pipeline, basado en los ejemplos de la documentacion otorgada.

- **Microservicio**: Como el microservicio solo es para la demostracion del pipeline se creo una pagina web sencilla a traves del agente de IA claude-code.

- **Propuestas de tests**: Se uso para proponer principales pruebas criticas, se tomaron solo un par para simplificar.

- **Consultas concretas del Dockerfile**: Consultas sobre las etapas y las secciones concretas del Dockerfile.

- **Troubleshooting general**: Cosas como errores de despliegue y entendimiento de logs.

- **Creacion de diagramas**: Con lenguaje Mermaid.

- **Creacion de Graficos de Grafana**: Graficos llamativos para que no quede muy simple.

- **Creacion de pipelines de k3s**: Desconocimiento general de la herramienta.

## Reflexion individual (EP3)

Daniel:

> Creo que esta evaluacion fue bastante valiosa, creo que me permitara dar un paso mas en mis proyectos, aplicando tecnicas para el trabajo eficiente y rapido en proyectos que requieren cierto nivel de sofisticadez de desarrollo. Como una vez le dije a mi profesor Gabriel Grobier: `"Me gusta eso de hacer una pega una vez, y luego no hacerla nunca mas"` (**Claro que en la practica no es asi, pero se entiende el mensaje**). En la posterior evaluacion se vieron muchisimos mas temas, en mi honesta opinion, demasiados, temas que en mi mas honesta opinion son vitales para el desarrollo de soluciones de manera efectiva, sin embargo, por falta de tiempo general siento que no pude profundizar mucho en los temas vistos en la ultima evaluacion, haciendo que tenga que recurrir a un uso de IA que en mi honesta opinion no es etico ni valioso.

## Reflexion individual (EFT)

> El Examen Final Transversal implica muchos elementos, algunos incluso que no han pasado por completo o a profundidad en la materia, haciendo que tenga que realizar investigaciones por mi cuenta de una forma u otra. Si bien todos los contenidos son interesantes en su propio merito y utiles en un entorno genuino de produccion, no puedo evitar pensar, yendo algo hacia atras y observando el proyecto en su totalidad en que la naturaleza del area devops puede ser la mejor representacion de la palabra **Sobreingenieria**. Siento que hay demasiados elementos en juego dentro del repositorio que me hace apreciar la complejidad del proyecto y hasta cuestionarme cuanto de esto es realmente necesario.
