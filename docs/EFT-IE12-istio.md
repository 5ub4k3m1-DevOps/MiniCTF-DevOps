# EFT-IE12 — Istio: service mesh para redes y métricas

Documenta la integración de **Istio** como service mesh del microservicio, para
gestionar el tráfico (redes) y observar el servicio (métricas) — EFT, IE12.

## 1. Qué se implementó

| Pieza | Archivo | Rol |
| --- | --- | --- |
| Inyección de sidecar | `k8s/10-app.yaml` | Anotación `sidecar.istio.io/inject: "true"` en el pod |
| Gateway | `k8s/50-istio.yaml` | Punto de entrada HTTP (ingress gateway, puerto 80) |
| VirtualService | `k8s/50-istio.yaml` | Enruta `/` → `mini-ctf:8080` |
| DestinationRule | `k8s/50-istio.yaml` | Balanceo round-robin + pool de conexiones (max 100) |

## 2. Arquitectura del mesh

```mermaid
flowchart LR
    U["Usuario<br/>(Tailscale)"] -->|"HTTP :<nodePort>"| IG["Istio Ingress Gateway"]
    IG -->|"VirtualService<br/>prefix /"| VS["mini-ctf Service :8080"]
    VS --> S["Pod app + sidecar Envoy"]
    S -->|"metrics :15090"| P["Prometheus"]
```

- El **ingress gateway** (Envoy, del perfil `default`) recibe el tráfico y lo
  enruta según el `Gateway` y `VirtualService`.
- El **sidecar Envoy** inyectado en el pod intercepta el tráfico hacia/desde la
  app y expone métricas en `:15090/stats/prometheus`.

## 3. Redes: gestión de tráfico

- `Gateway` declara el listener HTTP (puerto 80) sobre el ingress gateway.
- `VirtualService` dirige todo `prefix: /` al servicio `mini-ctf` (puerto 8080).
- `DestinationRule` define balanceo `ROUND_ROBIN` y un tope de 100 conexiones
  TCP por pool (control de recursos).

## 4. Métricas

El sidecar Envoy expone métricas de red en `:15090/stats/prometheus` (p. ej.
`istio_requests_total`). Se pueden verificar con:

```bash
kubectl -n mini-ctf exec deploy/mini-ctf -c istio-proxy -- \
  curl -s localhost:15090/stats/prometheus | grep istio_requests_total
```

La app además mantiene sus métricas de aplicación en `/metrics` (Prometheus),
por lo que el stack ya cubre tanto las métricas de negocio como las de red.

## 5. Instalación y setup (una vez, en la EC2)

Ver `k8s/README.md` → sección **Istio (service mesh)**. Resumen:

```bash
curl -L https://istio.io/downloadIstio | sh -
cd istio-* && export PATH=$PWD/bin:$PATH
istioctl install --set profile=default -y
kubectl patch svc istio-ingressgateway -n istio-system -p '{"spec":{"type":"NodePort"}}'
```

> El ingreso por NodePort es porque k3s (sin MetalLB) no asigna IP externa al
> servicio LoadBalancer del ingress gateway.

## 6. Relación con el pipeline

- El job `deploy` aplica `kubectl apply -f k8s/`, que incluye `50-istio.yaml`
  (Gateway/VirtualService/DestinationRule). Requiere Istio instalado.
- La inyección del sidecar ocurre al hacer rollout (el deploy fija la imagen por
  SHA, lo que recrea los pods y dispara la inyección).

## 7. Nota: CloudWatch descartado

La rúbrica IE12 menciona AWS CloudWatch para métricas. En este proyecto se optó
por mantener **Prometheus + Grafana** (ya integrados en EV3) como stack de
visualización, más las métricas de red de Istio. Se justifica: cumplen el mismo
objetivo (métricas clave para toma de decisiones) en un entorno cloud simulado.
