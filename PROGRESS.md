# Progreso EP3 — MiniCTF-DevOps

Bitácora del encargo de observabilidad. Entrega: **lunes 20:00**.
Trabajo en la rama `ep3`; se integra a `main` por PR.

## Arquitectura

- Microservicio FastAPI (Mini CTF) — base de EP2.
- Corre en **EC2 t2.medium (2 vCPU / 4 GB, Debian)**, accesible por **Tailscale**.
- Orquestado con **k3s** (Kubernetes ligero, un nodo).
- Imágenes en **ghcr.io/leinad745/mini-ctf**.
- Observabilidad **dentro del clúster**: Prometheus + Grafana + Pushgateway.
- Deploy automático: GitHub Actions → Tailscale → `kubectl apply` a k3s.

## Estado por indicador

| IE | Qué | Peso | Estado |
| --- | --- | --- | --- |
| IE1 | Monitoreo: `/metrics` + logs JSON + Prometheus/Grafana | 20% | ✅ código listo |
| IE2 | k3s en EC2, deploy por pipeline vía Tailscale | 20% | 🟡 código listo, falta infra |
| IE3 | Dashboard 4 métricas | 10% | 🟡 5 paneles; faltan deploy-time y cobertura |
| IE4 | Documentación + diagrama | 10% | ⬜ pendiente |
| IE5 | SonarQube + branch protection + auditoría | 20% | ⬜ pendiente |
| IE6 | Demostrar el freno del pipeline | 20% | ⬜ pendiente |

## Pasos

- [x] **1. IE1** — `app/observability.py`: `/metrics` + logs JSON. Test añadido.
- [x] **2. IE1/IE3** — Prometheus + Grafana (dashboard como código).
- [x] **—. infra** — un solo `docker-compose.yml` local (app + monitoreo).
- [x] **5. IE2** — manifiestos `k8s/` + pipeline deploy a k3s por Tailscale.
- [ ] **3. IE5** — scripts `audit/` + SonarCloud + branch protection.
- [ ] **4. IE6** — rama demo que frena el pipeline + evidencia.
- [ ] **6. IE3** — completar dashboard (tiempo de deploy + cobertura por Pushgateway).
- [ ] **7. IE4** — documentación, diagrama del pipeline, tabla de cumplimiento.
- [ ] **8. Entrega** — reflexión individual (sin IA), `git tag ep3-entrega`, push, AVA + correo.

## Pendientes de infra (los hace Daniel, ver k8s/README.md)

- [ ] Instalar k3s en la EC2.
- [ ] Secrets del repo: `TS_OAUTH_CLIENT_ID`, `TS_OAUTH_SECRET`, `KUBECONFIG_B64`.
- [ ] OAuth + ACL de Tailscale con `tag:ci` hacia la EC2:6443.
- [ ] Hacer pública la imagen en GHCR tras el primer push.
- [ ] Proteger el environment `production` con revisores (IE6).

## Verificación local

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest                 # 8 tests, ~96% cobertura
docker compose up -d --build   # app + Prometheus + Grafana + Pushgateway
```
