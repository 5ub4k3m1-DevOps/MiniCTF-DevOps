# Despliegue en Kubernetes (k3s en EC2) — IE2

El pipeline despliega el microservicio y su observabilidad en un clúster
**k3s** de un solo nodo (EC2 t2.medium — 2 vCPU / 4 GB, Debian), al que
GitHub Actions llega por **Tailscale** y aplica estos manifiestos con `kubectl`.

## Qué hay aquí

| Archivo | Recursos |
| --- | --- |
| `00-namespace.yaml` | Namespace `mini-ctf` |
| `10-app.yaml` | Deployment + Service (NodePort 30080) del microservicio |
| `20-prometheus.yaml` | Prometheus (ConfigMap + Deployment + Service) |
| `30-grafana.yaml` | Grafana (datasource + provider + Deployment + Service NodePort 30030) |
| `31-grafana-dashboards.configmap.yaml` | Dashboard (generado desde `monitoring/`) |
| `40-pushgateway.yaml` | Pushgateway (métricas del pipeline) |

Accesos una vez desplegado (por la IP de Tailscale de la EC2):

- App: `http://<IP-tailscale>:30080`
- Grafana: `http://<IP-tailscale>:30030`

## Checklist de setup (lo haces tú, una vez)

### 1. En la EC2: instalar k3s (con la IP de Tailscale en el certificado)

```bash
tailscale ip -4                 # IP de Tailscale de la EC2 (ej: 100.x.x.x)
curl -sfL https://get.k3s.io | INSTALL_K3S_EXEC="--tls-san <IP_TAILSCALE>" sh -
sudo kubectl get nodes          # debe verse Ready
```

> El `--tls-san` es imprescindible: sin él, el certificado de k3s no es válido
> para la IP de Tailscale y el runner falla con un error `x509`.
> Si ya instalaste k3s sin él: crea `/etc/rancher/k3s/config.yaml` con
> `tls-san:\n  - <IP_TAILSCALE>`, borra
> `/var/lib/rancher/k3s/server/tls/dynamic-cert.json` y reinicia k3s.

### 2. Hacer pública la imagen de GHCR

Tras el primer push del pipeline, en GitHub → tu perfil → Packages →
`mini-ctf` → Package settings → **Change visibility: Public**.
(Si la dejas privada, k3s necesita un `imagePullSecret`; avísame y lo agrego.)

### 3. Tailscale para el runner

- Crea un **OAuth client** en Tailscale (scope *devices*, tag `tag:ci`).
- En las ACL del tailnet, define `tag:ci` y permite que alcance al nodo EC2
  en el puerto `6443` (API de k3s).

### 4. Preparar el kubeconfig para el runner

En la EC2, el kubeconfig está en `/etc/rancher/k3s/k3s.yaml` y apunta a
`127.0.0.1`. Se cambia el `server:` por la **IP de Tailscale de la EC2** y se
codifica **todo el archivo** (no solo la IP) en base64:

```bash
sudo sed 's/127.0.0.1/<IP_TAILSCALE>/' /etc/rancher/k3s/k3s.yaml | base64 -w0
```

Esa línea larga es el valor del secret `KUBECONFIG_B64`. Incluye los
certificados de cliente, por eso va el archivo completo y no basta la IP.

### 5. Secrets del repositorio (Settings → Secrets → Actions)

| Secret | Qué es |
| --- | --- |
| `TS_OAUTH_CLIENT_ID` | Client ID del OAuth de Tailscale |
| `TS_OAUTH_SECRET` | Secret del OAuth de Tailscale |
| `KUBECONFIG_B64` | kubeconfig (paso 4) en base64 |
| `SNYK_TOKEN` | (ya existente) token de Snyk |

### 6. (IE6) Proteger el environment `production`

Settings → Environments → `production` → **Required reviewers**: te agregas.
Así el deploy queda detenido hasta aprobación manual.

## Probar los manifiestos a mano (opcional)

```bash
kubectl apply -f k8s/
kubectl -n mini-ctf get pods,svc
kubectl -n mini-ctf rollout status deployment/mini-ctf
```

## Regenerar el dashboard tras editarlo

```bash
kubectl create configmap grafana-dashboards -n mini-ctf \
  --from-file=monitoring/grafana/dashboards/mini-ctf.json \
  --dry-run=client -o yaml > k8s/31-grafana-dashboards.configmap.yaml
```
