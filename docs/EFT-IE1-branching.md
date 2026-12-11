# EFT-IE1 — Estrategia de ramificación y convenciones de repositorio

Documenta el modelo de ramificación y las buenas prácticas de uso del
repositorio del proyecto. Cubre los indicadores **IE1** (modelos de
ramificación y su aplicabilidad), **IE3** (flujo de trabajo colaborativo con
Git) e **IE5** (convenciones y buenas prácticas mediante documentación técnica).

## 1. Modelo de ramificación

Se adopta un **Git Flow simplificado**: dos ramas permanentes y dos tipos de
ramas temporales con prefijo.

| Rama | Tipo | Propósito | Protección |
| --- | --- | --- | --- |
| `main` | Permanente | Código estable y desplegable. Recibe cambios vía PR desde `develop` o `hotfix/*`. | PR obligatorio + checks |
| `develop` | Permanente | Integración de las `feature/*`. Dispara el pipeline CI completo (sin deploy). | PR recomendado |
| `feature/*` | Temporal | Desarrollo de una funcionalidad. Nace de `develop` y vuelve a `develop` por PR. | — |
| `hotfix/*` | Temporal | Corrección urgente en producción. Nace de `main` y vuelve a `main` (luego se sincroniza a `develop`). | — |

### Justificación de la elección

- **`main` + `develop`** separa el estado "desplegable" del "en integración",
  manteniendo producción siempre estable.
- **`feature/*`** aísla cada cambio para revisión por PR y trazabilidad.
- **`hotfix/*`** permite corregir producción sin arrastrar el trabajo en curso.

Frente a *trunk-based* (una rama + feature flags) o *GitHub Flow* (una rama +
PRs), se eligió este modelo porque el ciclo del curso exige evidenciar
explícitamente las etapas de integración (`develop`) y liberación (`main`),
además de demostrar ramas temporales con prefijo.

## 2. Convenciones de nombres de rama

- `feature/<descripcion>` — ej. `feature/istio-mesh`
- `hotfix/<descripcion>` — ej. `hotfix/fix-healthcheck`
- Descripción en **kebab-case** y minúsculas.

## 3. Convención de commits

**Conventional Commits**: `tipo(alcance): descripción`.

| Tipo | Uso |
| --- | --- |
| `feat` | Nueva funcionalidad |
| `fix` | Corrección de bug |
| `docs` | Documentación |
| `chore` | Mantenimiento (config, dependencias) |
| `refactor` | Refactor sin cambio de comportamiento |
| `ci` | Cambios en pipeline/CI |

El mensaje explica el **qué y el porqué** del cambio (la EFT exige documentar
cada paso y decisión en los commits).

## 4. Flujo de trabajo

```mermaid
graph TD
    M[main] -->|"PR"| D[develop]
    D -->|"ramifica"| F[feature/*]
    F -->|"PR a develop"| D
    M -->|"ramifica"| H[hotfix/*]
    H -->|"PR a main"| M
```

1. Desde `develop` actualizada: `git checkout -b feature/<nombre>`.
2. Desarrollar y commitear con mensajes convencionales.
3. Push y abrir **Pull Request a `develop`**.
4. El pipeline corre (test, build check, seguridad, calidad). Merge solo con checks verdes.
5. Tras mergear, borrar la rama `feature/*`.

### Hotfix

1. Desde `main`: `git checkout -b hotfix/<nombre>`.
2. Corregir, commitear y abrir **PR a `main`**.
3. Tras el merge, sincronizar a `develop` (`git merge main`).

## 5. Relación con el pipeline

| Evento | Ramas | Qué dispara |
| --- | --- | --- |
| `push` | `main`, `develop` | CI (test → build → security → sonar en main, acceptance). El **deploy** solo en `main`. |
| `pull_request` | `main`, `develop` | CI sin push de imagen ni deploy. |

Detalle: `.github/workflows/pipeline.yml`.

## 6. Protección de rama y revisión

- `main`: **Pull Request obligatorio** + **status checks requeridos** (pruebas,
  seguridad, SonarCloud) antes de mergear.
- Deploy detrás del environment `production` con **revisor obligatorio**.

Ver `docs/EV3-IE5-compliance.md` (branch protection) y
`docs/EV3-IE6-pipeline-gate.md` (gates y aprobación).
