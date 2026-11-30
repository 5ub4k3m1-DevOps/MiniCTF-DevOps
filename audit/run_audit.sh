#!/usr/bin/env bash
# =============================================================================
# Auditoria de cumplimiento y seguridad (IE5)
# -----------------------------------------------------------------------------
# Ejecuta dos controles y deja los reportes en audit/reports/:
#
#   1) pip-audit  -> Cadena de suministro: CVEs conocidos en las dependencias.
#                    Es el GATE de la auditoria: si hay vulnerabilidades, FALLA
#                    (exit != 0).
#
#   2) bandit     -> SAST del codigo Python. INFORMATIVO: la app es un CTF
#                    intencionalmente vulnerable (SQLi/SSTI/XSS en app/main.py),
#                    por lo que sus hallazgos se reportan pero NO hacen fallar la
#                    auditoria. Justificacion en docs/IE5-compliance.md.
#
# Uso:       bash audit/run_audit.sh
# Requiere:  pip install -r audit/requirements-audit.txt
# =============================================================================
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPORTS="$ROOT/audit/reports"
mkdir -p "$REPORTS"

echo "=== 1/2  Auditoria de dependencias (pip-audit) ==="
pip-audit -r "$ROOT/requirements.txt" --desc on | tee "$REPORTS/pip-audit.txt"
dep_status=${PIPESTATUS[0]}

echo
echo "=== 2/2  SAST del codigo (bandit) — informativo ==="
bandit -r "$ROOT/app" -f txt | tee "$REPORTS/bandit.txt" || true

echo
echo "=== Resumen de la auditoria ==="
if [ "$dep_status" -eq 0 ]; then
  echo "[OK]   Dependencias: sin CVEs conocidos."
else
  echo "[FALLA] Dependencias: pip-audit encontro vulnerabilidades -> $REPORTS/pip-audit.txt"
fi
echo "[INFO] SAST: ver $REPORTS/bandit.txt"
echo "       (los hallazgos en app/main.py son las vulnerabilidades INTENCIONALES del CTF)."

# El estado de salida depende solo del control de dependencias (el gate real).
exit "$dep_status"
