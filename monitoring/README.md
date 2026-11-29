# Observabilidad (IE1 + IE3)

Stack local para **ver** el microservicio: métricas, logs y un dashboard.

## Componentes

| Servicio | Puerto | Rol |
| --- | --- | --- |
| app (Mini CTF) | 8080 | Expone `/metrics` (Prometheus) y logs JSON a stdout |
| Prometheus | 9090 | Scrapea `/metrics` cada 10s |
| Grafana | 3000 | Dashboard provisionado desde el repo |
| Pushgateway | 9091 | Recibe métricas del pipeline (tiempo de deploy, cobertura) |

## Las 4 señales de IE1

- **Uso**: `http_requests_total` (por `handler`, `method`, `status`).
- **Errores**: `http_requests_total{status=~"5.."}`.
- **Disponibilidad**: endpoint `/health` + la serie `up{job="mini-ctf-app"}` de Prometheus.
- **Logs**: JSON por petición a stdout (`docker logs mini-ctf-app`).

> El despliegue **real** (producción) lo hace el pipeline contra k3s en la EC2
> (ver `k8s/`). Este stack con `docker compose` es solo para **desarrollo local**
> y para demostrar la observabilidad rápido.

## Cómo levantarlo

```bash
# Desde la raíz del repo (un solo compose: app + monitoreo)
docker compose up -d --build

# Generar algo de tráfico
curl localhost:8080/health
curl -X POST localhost:8080/api/sqli -H 'Content-Type: application/json' \
  -d '{"username":"admin'\'' OR '\''1'\''='\''1'\'' -- ","password":"x"}'
```

- Métricas crudas: <http://localhost:8080/metrics>
- Prometheus (targets): <http://localhost:9090/targets>
- Grafana (dashboard **Mini CTF - Observabilidad**): <http://localhost:3000>
  - Usuario `admin` / clave `admin` (o acceso anónimo de solo lectura).

```bash
# Ver logs estructurados del servicio
docker logs mini-ctf-app | tail

# Bajar el stack
docker compose down
```
