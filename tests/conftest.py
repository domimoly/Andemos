import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from andemos.base import cargar, conectar
from andemos.limpiar import leer, limpiar


@pytest.fixture(scope="session")
def limpio():
    return limpiar()


@pytest.fixture
def ruta(tmp_path, limpio):
    db = conectar(tmp_path / "prueba.db")
    cargar(db, limpio)
    db.close()
    return tmp_path / "prueba.db"


@pytest.fixture
def db(ruta):
    db = conectar(ruta)
    yield db
    db.close()


@pytest.fixture
def red():
    return leer("estado")
