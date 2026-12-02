"""
tests/test_script_engine.py
Test unitari sul motore di scripting SpazioScript Linux (ScriptEngine).
"""

import os
import pytest
from core.archive_loader import ArchiveLoader
from engines.script_engine import (
    ScriptEngine, RisultatoScriptTecnica, SCRIPT_PREDEFINITI
)


@pytest.fixture
def archivio():
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "archivio_esempio.csv")
    arch, _ = ArchiveLoader.load_from_file(sample_path)
    return arch


def test_esecuzione_script_predefiniti(archivio):
    engine = ScriptEngine(archivio)
    for nome, codice in SCRIPT_PREDEFINITI.items():
        res = engine.esegui_script(
            codice_script=codice,
            ruote_default=["BA", "CA"],
            colpi_default=9,
            interrompi_primo_esito=True,
            poste={1: 1.0, 2: 1.0, 3: 0.0, 4: 0.0}
        )
        assert isinstance(res, RisultatoScriptTecnica)
        assert res.successo is True, f"Errore in '{nome}': {res.errore_msg}"


def test_script_calcolo_economico_e_casi(archivio):
    engine = ScriptEngine(archivio)
    codice = """
for i in range(IndiceInizio, min(IndiceInizio + 30, IndiceFine + 1), 10):
    n = Estratto(i, "BA", 1)
    ImpostaGiocata(1, [n, Vertibile(n), Diametrale(n)], ["BA"], colpi=9)
    Gioca(i)
    Scrivi(f"Giocato caso su {n}")
"""
    res = engine.esegui_script(
        codice_script=codice,
        ruote_default=["BA"],
        colpi_default=9,
        poste={1: 2.0, 2: 1.0, 3: 0.0, 4: 0.0}
    )
    assert res.successo is True
    assert res.totale_casi >= 1
    assert len(res.casi) == res.totale_casi
    assert len(res.log_output) == res.totale_casi
    assert res.spesa_complessiva > 0.0


def test_script_gestione_errori_sicura(archivio):
    engine = ScriptEngine(archivio)
    codice_errato = """
for i in range(10):
    x = 1 / 0
"""
    res = engine.esegui_script(codice_script=codice_errato)
    assert res.successo is False
    assert "ZeroDivisionError" in res.errore_msg
