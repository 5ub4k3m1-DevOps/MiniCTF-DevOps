# EFT-IE7 — Publicación de la imagen en Docker Hub

Documenta la publicación de la imagen del microservicio en **Docker Hub** (y su
registro primario GHCR) como parte del pipeline (EFT — IE7).

## 1. Publicación en dos registros

El job `build` construye la imagen y, si las pruebas (`test`) pasan, la publica
en **dos registros**:

| Registro | Imagen | Uso |
| --- | --- | --- |
| GitHub Container Registry | `ghcr.io/5ub4k3m1-devops/mini-ctf` | Deploy real (k3s la pull por SHA) |
| Docker Hub | `<usuario>/mini-ctf` | Publicación solicitada por la rúbrica |

Ambas se etiquetan con `:${{ github.sha }}` (trazabilidad) y `:latest`.

```mermaid
flowchart LR
    test["test (pytest + cobertura)"] --> build["build: docker buildx"]
    build -->|"push"| GHCR[("ghcr.io")]
    build -->|"push"| DH[("Docker Hub")]
    GHCR -.->|"pull por SHA"| k3s[("k3s (deploy)")]
```

## 2. Cómo entra en el pipeline

- El push ocurre **solo en push a `main`** y **solo si `test` pasa** (el job
  `build` tiene `needs: test`).
- Login a GHCR con `GITHUB_TOKEN` y a Docker Hub con `DOCKERHUB_USERNAME` +
  `DOCKERHUB_TOKEN`.
- En PRs, la imagen solo se construye (`load`, sin push) para validar el build.

## 3. Configuración (una vez)

Secrets de GitHub (Settings → Secrets → Actions):

| Secret | Qué es |
| --- | --- |
| `DOCKERHUB_USERNAME` | Usuario de Docker Hub (en minúsculas) |
| `DOCKERHUB_TOKEN` | Access token de Docker Hub (no la contraseña) |

Crear el token: Docker Hub → Account Settings → Security → New Access Token.

> Haz la imagen **pública** en Docker Hub (Repository → Settings → Visibility →
> Public) para que el evaluador pueda verla.

## 4. Por qué GHCR y Docker Hub

- **GHCR** se mantiene como registro de despliegue porque el pipeline ya
  publica ahí con `GITHUB_TOKEN` (sin secretos extra) y k3s hace pull de esa
  imagen por SHA.
- **Docker Hub** se añade para cumplir explícitamente la rúbrica (publicación
  de la imagen en Docker Hub).

Ambos son registros OCI compatibles; la misma imagen (mismo `Dockerfile`) se
publica en los dos.
