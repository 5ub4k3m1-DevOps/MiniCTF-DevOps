# IE6 — El pipeline como *gate* de calidad

**Objetivo del indicador:** demostrar que el pipeline **impide que un cambio
defectuoso llegue a producción**. No basta con que el pipeline exista: hay que
mostrar que, ante un cambio malo, **se detiene y bloquea el despliegue**.

Este proyecto tiene **dos gates** que cumplen eso:

---

## 1. Gate automático (calidad del código)

El `deploy` solo corre si **todos** los jobs previos pasan. El encadenamiento
está en `.github/workflows/pipeline.yml`:

```txt
test  ──► build   ─┐
  └───► security ──┼─► deploy  (needs: [test, build, security])
                   │   if: push a main
                   │   environment: production
```

- `build` tiene `needs: test`
- `security` tiene `needs: test`
- `deploy` tiene `needs: [test, build, security]`

Es decir: **si `test` falla, `build`, `security` y `deploy` no se ejecutan**
(quedan *skipped*). El despliegue es físicamente imposible con los tests rojos.

Además, dentro de cada gate hay umbrales concretos:

| Gate | Job | Umbral que frena el pipeline |
| --- | --- | --- |
| Pruebas | `test` | `pytest --cov-fail-under=70` (falla si algún test falla **o** la cobertura baja de 70%) |
| Seguridad | `security` | `snyk test --severity-threshold=high` (falla si hay vulnerabilidades altas/críticas) |

### Por qué el gate *bloquea de verdad*: branch protection

Un check en rojo, por sí solo, es solo informativo: alguien podría mergear
igual. Lo que convierte el check en un **bloqueo real** es la **protección de
rama** en `main`, que exige que el check `Pruebas unitarias` esté verde para
poder mergear.

> Configuración (una vez): Settings → Branches → Add branch ruleset / protection
> rule para `main` → **Require status checks to pass** → seleccionar
> **`Pruebas unitarias`** (y opcionalmente `Analisis de seguridad` y
> `Build y push imagen (ghcr)`) → **Require a pull request before merging**.

Con eso, un PR con los tests rojos muestra **"Merging is blocked"** y el botón
de merge queda deshabilitado → el cambio **no puede entrar a `main`** → **no se
despliega**.

---

## 2. Gate manual (aprobación humana)

Aun cuando un cambio pasa todos los tests, el `deploy` está detrás del
**environment `production`**, que exige un **revisor**. El job queda en estado
**"Waiting"** hasta que una persona lo aprueba.

> Configuración (una vez): Settings → Environments → `production` →
> **Required reviewers** → agregarte.

Esto demuestra el control de cambios: ningún despliegue a producción ocurre sin
una aprobación explícita.

---

## Demostración reproducible (para la evidencia)

La idea: introducir una **regresión real** en una rama desechable, abrir un PR y
mostrar que el pipeline la **frena** antes de desplegar. La rama **no se
mergea** nunca: ese es justamente el punto.

### A) Gate de pruebas — un cambio que rompe `/health`

```bash
# Partimos desde main actualizado
git checkout main && git pull origin main

# Rama desechable para el demo
git checkout -b demo/ie6-gate

# Regresión: /health deja de responder el contrato esperado
sed -i 's/{"status": "ok"}/{"status": "degraded"}/' app/main.py

git commit -am "demo(IE6): rompe /health a proposito para probar el gate"
git push origin demo/ie6-gate
```

Luego, en GitHub: **abrir un Pull Request `demo/ie6-gate` → `main`**.

**Qué va a pasar (evidencia a capturar):**

1. El job **`Pruebas unitarias` falla** — `test_health_ok` esperaba
   `{"status": "ok"}` y recibió `{"status": "degraded"}`.
2. **`Build`, `Analisis de seguridad` y `Deploy` quedan *skipped*** (dependen de
   `test`). → *El despliegue nunca ocurre.*
3. Con branch protection activa, el PR muestra **"Required statuses must pass …
   / Merging is blocked"** y el botón de merge queda gris.

**Capturas:** (a) el check `Pruebas unitarias` en rojo + los demás *skipped*;
(b) el banner "Merging is blocked" del PR.

> Limpieza: **cerrar el PR sin mergear** y borrar la rama
> (`git push origin --delete demo/ie6-gate`). El cambio roto nunca toca `main`.

### B) (Opcional) Gate de seguridad — dependencia vulnerable

Mismo procedimiento, pero el cambio agrega una dependencia con una
vulnerabilidad alta conocida al `requirements.txt` (p. ej. una versión antigua
de `requests`). El job **`Analisis de seguridad`** falla por
`--severity-threshold=high` y vuelve a bloquear el deploy. Sirve para mostrar
que el gate no es solo de tests, también de seguridad.

### C) Gate manual — aprobación en `production`

Con un cambio **bueno** (que pasa todo) mergeado a `main`: el job `deploy` se
detiene en **"Waiting"** esperando tu aprobación.

📸 **Captura:** la pantalla "Review pending deployments" / el job en estado
*Waiting* con el botón **Approve and deploy**.

---

## Checklist de evidencia IE6

- [ ] Captura: PR con `Pruebas unitarias` en **rojo** y `Deploy` **skipped**.
- [ ] Captura: PR con **"Merging is blocked"** (branch protection actuando).
- [ ] Captura: `deploy` en **"Waiting"** por el *required reviewer* (gate manual).
- [ ] Captura: deploy **aprobado y verde** tras un cambio correcto.
- [ ] (Opcional) Captura: `Analisis de seguridad` en rojo por dependencia vulnerable.
