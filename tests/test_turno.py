import subprocess, sys, time
import pytest
import turno


@pytest.fixture(autouse=True)
def cerrojo(tmp_path, monkeypatch):
    monkeypatch.setattr(turno, "CERROJO", tmp_path / "turno")


def test_devuelve_el_codigo_de_la_orden():
    assert turno.con_turno("x", 0, [sys.executable, "-c", "raise SystemExit(3)"], memoria=lambda: 9999) == 3
    assert turno.quien() == "nadie"


def test_sin_memoria_no_lanza_nada(tmp_path):
    marca = tmp_path / "marca"
    r = turno.con_turno("x", 500, [sys.executable, "-c", f"open(r'{marca}','w')"], minutos=0, memoria=lambda: 100)
    assert r == 75 and not marca.exists()


def test_el_segundo_espera_al_primero(tmp_path):
    uno = subprocess.Popen([sys.executable, "-c", f"""
import sys, pathlib; sys.path.insert(0, r'{turno.RAIZ / 'herramientas'}')
import turno; turno.CERROJO = pathlib.Path(r'{turno.CERROJO}')
turno.con_turno('uno', 0, [sys.executable, '-c', 'import time; print(1, flush=True); time.sleep(4)'], memoria=lambda: 9999)"""], stdout=subprocess.PIPE, text=True)
    assert uno.stdout.readline().strip() == "1"
    assert turno.quien() == "uno"
    assert turno.con_turno("dos", 0, [sys.executable, "-c", ""], minutos=0, memoria=lambda: 9999) == 75      # no se cuela
    t = time.time(); assert turno.con_turno("dos", 0, [sys.executable, "-c", ""], minutos=1, memoria=lambda: 9999) == 0
    assert time.time() - t > 1; uno.wait()


def test_si_el_primero_muere_se_suelta():
    uno = subprocess.Popen([sys.executable, "-c", f"""
import sys, pathlib; sys.path.insert(0, r'{turno.RAIZ / 'herramientas'}')
import turno, os; turno.CERROJO = pathlib.Path(r'{turno.CERROJO}')
def muere(): print(1, flush=True); os._exit(1)
turno.con_turno('uno', 0, [], memoria=muere)"""], stdout=subprocess.PIPE, text=True)
    assert uno.stdout.readline().strip() == "1"; uno.wait()
    assert turno.con_turno("dos", 0, [sys.executable, "-c", ""], minutos=0, memoria=lambda: 9999) == 0
