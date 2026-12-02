"""
tests/test_archive_loader.py
Test su caricamento archivi, normalizzazione, gestione errori e indici.
"""

import os
import tempfile
import datetime
from core.archive_loader import ArchiveLoader, parse_date_flexible
from core.models import ArchivioLotto, Estrazione


def test_parse_date_flexible():
    assert parse_date_flexible("2023-01-05") == datetime.date(2023, 1, 5)
    assert parse_date_flexible("05/01/2023") == datetime.date(2023, 1, 5)
    assert parse_date_flexible("05-01-2023") == datetime.date(2023, 1, 5)
    assert parse_date_flexible("2023/01/05") == datetime.date(2023, 1, 5)
    assert parse_date_flexible("05.01.2023") == datetime.date(2023, 1, 5)
    assert parse_date_flexible("non-una-data") is None


def test_load_sample_archive():
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "archivio_esempio.csv")
    assert os.path.exists(sample_path)

    archivio, report = ArchiveLoader.load_from_file(sample_path)
    assert len(archivio) > 0
    assert report.estrazioni_caricate == len(archivio)

    # Verifica ordinamento cronologico
    dates = [e.data for e in archivio.estrazioni]
    assert dates == sorted(dates)

    # Verifica estrazione per indice e concorso
    est0 = archivio.get_by_index(0)
    assert est0 is not None
    assert archivio.get_by_concorso(est0.id_concorso) == est0
    assert archivio.get_by_date(est0.data) == est0

    # Verifica numeri presenti su Bari
    nums_ba = est0.get_numeri("BA")
    assert len(nums_ba) == 5
    assert all(1 <= n <= 90 for n in nums_ba)


def test_inverted_index_and_queries():
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "archivio_esempio.csv")
    archivio, _ = ArchiveLoader.load_from_file(sample_path)

    # Cerca il numero 90 in prima posizione su BA
    occ = archivio.find_occurrences(90, ruote=["BA"], posizione=1)
    assert len(occ) >= 1
    idx, ruota, pos = occ[0]
    assert ruota == "BA"
    assert pos == 1

    # Ambo 10 - 40 su BA al concorso 10005
    pair_occ = archivio.find_pair_occurrences(10, 40, ruote=["BA"])
    assert len(pair_occ) >= 1

    # Colpi successivi
    subseq = archivio.get_subsequent_extractions(idx, k_colpi=5)
    assert 1 <= len(subseq) <= 5
    assert subseq[0].data > archivio[idx].data


def test_resilience_malformed_archive():
    # Crea un file temporaneo con righe malformate, numeri fuori range e date invalide
    content = """# Archivio di test con errori
Data;Ruota;N1;N2;N3;N4;N5
2023-01-01;BA;10;20;30;40;50
DATA_SBAGLIATA;BA;1;2;3;4;5
2023-01-02;BA;10;20;999;40;50
2023-01-03;BA;10;20;30
2023-01-04;BA;5;15;25;35;45
"""
    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".csv") as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        archivio, report = ArchiveLoader.load_from_file(tmp_path)
        # Solo le righe 2023-01-01 e 2023-01-04 sono valide
        assert len(archivio) == 2
        assert report.righe_ignorate >= 3
        assert report.has_warnings
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def test_export_and_reimport():
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "archivio_esempio.csv")
    archivio, _ = ArchiveLoader.load_from_file(sample_path)

    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".csv") as tmp:
        tmp_export = tmp.name

    try:
        ok = ArchiveLoader.export_to_csv(archivio, tmp_export)
        assert ok
        reloaded, report = ArchiveLoader.load_from_file(tmp_export)
        assert len(reloaded) == len(archivio)
    finally:
        if os.path.exists(tmp_export):
            os.remove(tmp_export)
