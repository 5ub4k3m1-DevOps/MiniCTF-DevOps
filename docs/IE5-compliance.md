# IE5 — Cumplimiento (compliance) y calidad del código

**Objetivo del indicador:** evidenciar controles de **calidad y seguridad** sobre
el código, con **análisis estático (SonarQube/SonarCloud)**, **protección de la
rama** principal y una **auditoría** reproducible.

Este proyecto cubre IE5 con tres piezas:

| Pieza | Herramienta | Dónde |
| --- | --- | --- |
| Calidad + Quality Gate | **SonarCloud** | job `sonar` del pipeline |
| Protección de rama | **Branch protection** en `main` | GitHub Settings |
| Auditoría (supply chain + SAST) | **pip-audit + bandit** | `audit/run_audit.sh` (local y en el job `security`) |

---

## 1. SonarCloud (análisis estático + Quality Gate)

El job `sonar` del pipeline (`.github/workflows/pipeline.yml`):
1. descarga el `coverage.xml` que genera el job `test`,
2. corre `SonarSource/sonarqube-scan-action` contra `https://sonarcloud.io`,
3. con `-Dsonar.qualitygate.wait=true`: **espera el veredicto del Quality Gate
   y falla el job si sale rojo**.

La configuración vive en `sonar-project.properties` (sources, tests, versión de
Python, ruta de cobertura y exclusiones).

### Setup en SonarCloud (lo haces tú, una vez)

1. Entra a <https://sonarcloud.io> con tu cuenta de GitHub y **crea la
   organización** ligada a `5ub4k3m1-DevOps`.
2. **+ → Analyze new project → importa `MiniCTF-DevOps`.**
3. Copia la **Organization Key** y la **Project Key** y pégalas en
   `sonar-project.properties` (reemplaza `TU_ORG_SONARCLOUD` y `TU_PROJECT_KEY`).
4. ⚠️ **Desactiva el Automatic Analysis**: en el proyecto → **Administration →
   Analysis Method → desactiva "Automatic Analysis"**. Usamos análisis por CI;
   si ambos quedan activos, el scan falla con
   *"You are running CI analysis while Automatic Analysis is enabled"*.
5. Genera un token: **My Account → Security → Generate Token**.
6. En GitHub → repo → Settings → Secrets → Actions → **New secret**
   `SONAR_TOKEN` = ese token.

### Convertirlo en gate real (branch protection)

Para que el Quality Gate **bloquee el merge**, agrega su check a la protección de
rama de `main` (misma pantalla que `Pruebas unitarias`):
**Require status checks → añade `SonarCloud Code Analysis`**.
Así, si el gate sale rojo, el PR muestra *"Merging is blocked"*.

---

## 2. Protección de rama (ya configurada en IE6)

`main` exige **Pull Request** + **status checks en verde** antes de mergear. Eso
impide commits directos y cambios que no pasan el pipeline. Checks requeridos:

- `Pruebas unitarias` (tests + cobertura ≥ 70%)
- `Analisis de seguridad` (Snyk + auditoría pip-audit)
- `SonarCloud Code Analysis` (Quality Gate)

Ver también `docs/IE6-pipeline-gate.md`.

---

## 3. Auditoría reproducible (`audit/`)

`audit/run_audit.sh` ejecuta dos controles y deja los reportes en
`audit/reports/`:

| Control | Herramienta | Criterio |
| --- | --- | --- |
| Cadena de suministro | `pip-audit` | **Gate**: falla si hay CVEs en las dependencias |
| SAST del código | `bandit` | **Informativo** (ver nota de vulnerabilidades intencionales) |

El **mismo script** corre en local y dentro del job `security` del pipeline, así
la auditoría queda *enforced* en cada PR.

```bash
pip install -r audit/requirements-audit.txt
bash audit/run_audit.sh
```

Estado actual: `pip-audit` → **sin CVEs conocidos**; `bandit` → 2 hallazgos, ambos
**intencionales** (ver abajo).

---

## Nota clave: vulnerabilidades INTENCIONALES del CTF

La app es un laboratorio educativo con **SQLi, SSTI y XSS a propósito**
(`app/main.py`) y un flag/credencial de demo (`app/config.py`). Son el objeto de
aprendizaje, **no defectos a corregir**. Para que los controles reflejen la
calidad del *resto* del código sin ocultar que existen:

- **SonarCloud:** se ignoran las reglas de inyección **solo en `app/main.py`**
  vía `sonar.issue.ignore.multicriteria` (reglas `python:S3649`, `S2077`,
  `S5131`, `S5334`). El resto del código sí se evalúa normalmente.
- **bandit:** se reporta pero es **informativo** (no hace fallar la auditoría);
  los hallazgos `B608` (SQLi) y `B105` (password de demo) son los esperados.
- **pip-audit:** no se toca — audita dependencias de terceros, donde no hay
  vulnerabilidades intencionales; es el gate honesto de seguridad.

Esta decisión queda documentada aquí de forma explícita (transparencia de
compliance: no se esconden los hallazgos, se justifican y se acotan).

---

## Checklist de evidencia IE5

- [ ] Proyecto visible en SonarCloud con **Quality Gate: Passed** y % de cobertura.
- [ ] Captura del job `sonar` **verde** en Actions.
- [ ] `SonarCloud Code Analysis` listado como **check requerido** en branch protection.
- [ ] Captura de la regla de **branch protection** de `main`.
- [ ] Salida de `bash audit/run_audit.sh` (o el job `security` en verde) mostrando
      `pip-audit` sin CVEs.
