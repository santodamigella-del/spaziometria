"""
tests/test_online_updater.py
Test unitari sul modulo di aggiornamento online, scraping HTML, estrazione ZIP e merge incrementale.
"""

import datetime
import io
import zipfile
import pytest
from core.models import ArchivioLotto, Estrazione
from core.archive_loader import ArchiveLoader, ArchiveParseReport
from core.online_updater import OnlineUpdater, UpdateResult, FONTI_PREDEFINITE


def test_merge_incrementale_estrazioni():
    est1 = Estrazione(id_concorso=10001, data=datetime.date(2023, 1, 3), ruote={"BA": (1, 2, 3, 4, 5)})
    est2 = Estrazione(id_concorso=10002, data=datetime.date(2023, 1, 5), ruote={"BA": (10, 20, 30, 40, 50)})
    arch_base = ArchivioLotto([est1, est2])

    assert len(arch_base) == 2

    # Nuove estrazioni: una sovrapposta e due nuove
    est2_dup = Estrazione(id_concorso=10002, data=datetime.date(2023, 1, 5), ruote={"BA": (10, 20, 30, 40, 50), "CA": (6, 7, 8, 9, 10)})
    est3 = Estrazione(id_concorso=10003, data=datetime.date(2023, 1, 7), ruote={"BA": (11, 22, 33, 44, 55)})
    est4 = Estrazione(id_concorso=10004, data=datetime.date(2023, 1, 10), ruote={"BA": (5, 15, 25, 35, 45)})

    arch_fuso, nuove = OnlineUpdater.unisci_estrazioni(arch_base, [est2_dup, est3, est4])

    assert nuove == 2
    assert len(arch_fuso) == 4
    dates = [e.data for e in arch_fuso.estrazioni]
    assert dates == sorted(dates)
    est2_fusa = arch_fuso.get_by_concorso(10002)
    assert est2_fusa is not None
    assert "CA" in est2_fusa.ruote


def test_parsing_html_estrazioni_lottoced_xaming():
    # Simula una pagina HTML con tabella estrazioni tipica di LottoCED o Xaming
    html_sample = """
    <!DOCTYPE html>
    <html>
    <head><title>Estrazioni del Lotto - LottoCED</title></head>
    <body>
        <h2>Estrazione del 19 Novembre 2026 - Concorso n. 140</h2>
        <table class="tabella-lotto">
            <tr><th>Ruota</th><th>Estratti</th></tr>
            <tr><td>Bari</td><td>10</td><td>20</td><td>30</td><td>40</td><td>50</td></tr>
            <tr><td>Cagliari</td><td>01</td><td>12</td><td>23</td><td>34</td><td>45</td></tr>
            <tr><td>Firenze</td><td>05</td><td>15</td><td>25</td><td>35</td><td>55</td></tr>
            <tr><td>Genova</td><td>02</td><td>14</td><td>26</td><td>38</td><td>50</td></tr>
            <tr><td>Milano</td><td>11</td><td>22</td><td>33</td><td>44</td><td>55</td></tr>
            <tr><td>Napoli</td><td>09</td><td>18</td><td>27</td><td>36</td><td>45</td></tr>
            <tr><td>Palermo</td><td>03</td><td>13</td><td>23</td><td>43</td><td>63</td></tr>
            <tr><td>Roma</td><td>07</td><td>17</td><td>27</td><td>37</td><td>47</td></tr>
            <tr><td>Torino</td><td>04</td><td>14</td><td>24</td><td>34</td><td>44</td></tr>
            <tr><td>Venezia</td><td>08</td><td>18</td><td>28</td><td>38</td><td>48</td></tr>
            <tr><td>Nazionale</td><td>06</td><td>16</td><td>26</td><td>36</td><td>46</td></tr>
        </table>
    </body>
    </html>
    """
    report = ArchiveParseReport()
    estrazioni = ArchiveLoader._parse_html_page(html_sample, report)

    assert len(estrazioni) == 1
    est = estrazioni[0]
    assert est.data == datetime.date(2026, 11, 19)
    assert est.id_concorso == 140
    assert len(est.ruote) == 11
    assert est.get_numeri("BA") == (10, 20, 30, 40, 50)
    assert est.get_numeri("NZ") == (6, 16, 26, 36, 46)


def test_fonti_predefinite_presenti():
    assert "LottoCED (Estrazioni Web - lottoced.com)" in FONTI_PREDEFINITE
    assert "Xaming / Xamig (Portale Statistico - xamig.com)" in FONTI_PREDEFINITE
    assert "Silop Spaziometria (Archivio Televideo TXT - silop.it)" in FONTI_PREDEFINITE
    assert "🔄 Aggiornamento Automatico Multi-Fonte (Consigliato)" in FONTI_PREDEFINITE


def test_gestione_errori_url_non_valido():
    res = OnlineUpdater.esegui_aggiornamento(None, url_sorgente="")
    assert not res.successo
    assert "non valido" in res.messaggio or len(res.log) > 0


def test_gestione_errori_rete_senza_crash():
    res = OnlineUpdater.esegui_aggiornamento(
        None,
        url_sorgente="https://unreachable-domain-123456789.org/archivio.csv",
        timeout=1
    )
    assert not res.successo
    assert res.archivio_aggiornato is None
    assert len(res.log) > 0


def test_modalita_auto_multi_senza_crash():
    # In ambiente sandbox / offline, AUTO_MULTI deve scorrere le fonti e restituire esito chiaro senza crash
    res = OnlineUpdater.esegui_aggiornamento(None, url_sorgente="AUTO_MULTI", timeout=1)
    assert isinstance(res, UpdateResult)
    assert len(res.log) > 0
