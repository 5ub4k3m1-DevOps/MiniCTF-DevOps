"""Pruebas de aceptacion (EFT — IE13).

Validan la aplicacion **empaquetada y ejecutada como contenedor** (caja negra,
solo HTTP), no el codigo fuente directamente. Requieren un contenedor corriendo
con la app expuesta en `APP_URL` (default `http://localhost:8080`).
"""

import os
import time

import httpx
import pytest

BASE_URL = os.environ.get("APP_URL", "http://localhost:8080")

pytestmark = pytest.mark.acceptance


def _wait_ready(timeout: int = 30) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(f"{BASE_URL}/health", timeout=2)
            if r.status_code == 200:
                return
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError(f"la app en {BASE_URL} no respondio en {timeout}s")


@pytest.fixture(scope="session", autouse=True)
def _app_ready():
    _wait_ready()


def test_health_ok():
    r = httpx.get(f"{BASE_URL}/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_index_sirve_ui():
    r = httpx.get(f"{BASE_URL}/")
    assert r.status_code == 200


def test_sqli_aceptacion():
    r = httpx.post(
        f"{BASE_URL}/api/sqli",
        json={"username": "admin' OR '1'='1' -- ", "password": "x"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["solved"] is True
    assert body["flag"].startswith("FLAG{")


def test_ssti_aceptacion():
    r = httpx.post(f"{BASE_URL}/api/ssti", json={"payload": "{{ config.SECRET_FLAG }}"})
    assert r.status_code == 200
    body = r.json()
    assert body["solved"] is True
    assert body["flag"].startswith("FLAG{")


def test_xss_aceptacion():
    r = httpx.post(f"{BASE_URL}/api/xss", json={"payload": "<script>alert(1)</script>"})
    assert r.status_code == 200
    body = r.json()
    assert body["solved"] is True
    assert body["flag"].startswith("FLAG{")


def test_metrics_expuestas():
    r = httpx.get(f"{BASE_URL}/metrics")
    assert r.status_code == 200
    assert "http_requests_total" in r.text
