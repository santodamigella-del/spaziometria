"""
engines/formazioni_classiche.py
Motore per il calcolo statistico delle Formazioni Classiche e Tradizionali del Lotto
(Figure, Cadenze, Decine, Radicali, Gemelli, Vertibili, Diametrali, Terzine Simmetriche),
ispirato alle funzioni storiche di Spaziometria (LuigiB).
"""

from dataclasses import dataclass, field
from datetime import date
from typing import List, Dict, Optional, Tuple, Set
from core.models import ArchivioLotto, RUOTE_STANDARD, RUOTE_NOMI, normalize_ruota
from core.math_utils import vertibile, diametrale, diametrale_in_decina, complemento_90, complemento_91


@dataclass
class StatisticaFormazione:
    """Rappresenta le statistiche di una specifica formazione classica su una o più ruote."""
    categoria: str          # "Figure", "Cadenze", "Decine", "Radicali", "Gemelli", "Vertibili", etc.
    nome: str               # es. "Figura 1", "Cadenza 7", "Coppia Vertibile 12-21"
    numeri: List[int]
    quantita_numeri: int
    ruota: str              # Ruota specifica o "TUTTE"
    sorte: str              # "Estratto", "Ambo", "Terno"
    frequenza: int = 0
    ritardo_attuale: int = 0
    ritardo_massimo: int = 0
    indice_rs: float = 0.0  # Ritardo Attuale / Ritardo Massimo
    data_ultimo_esito: Optional[date] = None
    id_concorso_ultimo_esito: Optional[int] = None
    numeri_ultimo_esito: List[int] = field(default_factory=list)


def genera_dizionario_formazioni() -> Dict[str, Dict[str, List[int]]]:
    """Genera l'intero set delle formazioni classiche della tradizione lottologica italiana."""
    formazioni: Dict[str, Dict[str, List[int]]] = {}

    # 1. Le 9 Figure (10 numeri per figura)
    figure = {}
    for f in range(1, 10):
        nums = [n for n in range(1, 91) if ((n - 1) % 9 + 1) == f]
        figure[f"Figura {f}"] = nums
    formazioni["Figure (9 da 10 numeri)"] = figure

    # 2. Le 10 Cadenze (9 numeri per cadenza)
    cadenze = {}
    for c in range(10):
        nums = [n for n in range(1, 91) if (n % 10) == c]
        cadenze[f"Cadenza {c}"] = nums
    formazioni["Cadenze (10 da 9 numeri)"] = cadenze

    # 3. Le 9 Decine Naturali (10 numeri per decina)
    decine = {}
    for d in range(9):
        ini = d * 10 + 1
        fin = (d + 1) * 10
        decine[f"Decina {ini}-{fin}"] = list(range(ini, fin + 1))
    formazioni["Decine Naturali (9 da 10 numeri)"] = decine

    # 4. Gli 8 Radicali (Quartine radicali tradizionali: base, zerato, gemello, vertibile)
    radicali = {
        "Radicale 1": [1, 10, 89, 90],
        "Radicale 2": [2, 20, 22, 29],
        "Radicale 3": [3, 30, 33, 39],
        "Radicale 4": [4, 40, 44, 49],
        "Radicale 5": [5, 50, 55, 59],
        "Radicale 6": [6, 60, 66, 69],
        "Radicale 7": [7, 70, 77, 79],
        "Radicale 8": [8, 80, 88, 89],
    }
    formazioni["Radicali (8 quartine)"] = radicali

    # 5. Gli 8 Gemelli
    formazioni["Gemelli (1 ottina)"] = {
        "Gli 8 Gemelli": [11, 22, 33, 44, 55, 66, 77, 88]
    }

    # 6. Le 45 Coppie Vertibili canoniche (28 a cifre invertite + 9 numeretti/zerati + 8 gemelli)
    vertibili = {}
    coppie_v_viste = set()
    for n in range(1, 91):
        v = vertibile(n)
        if n != v:
            coppia = tuple(sorted((n, v)))
            if coppia not in coppie_v_viste:
                coppie_v_viste.add(coppia)
                vertibili[f"Vertibile {coppia[0]:02d}-{coppia[1]:02d}"] = list(coppia)
    formazioni["Coppie Vertibili (45 coppie)"] = vertibili

    # 7. Le 45 Coppie Diametrali (Distanza 45)
    diametrali = {}
    for n in range(1, 46):
        d = diametrale(n)
        diametrali[f"Diametrale {n:02d}-{d:02d}"] = [n, d]
    formazioni["Coppie Diametrali (dist. 45)"] = diametrali

    # 8. Le 45 Coppie Diametrali in Decina (Distanza 5 nella decina)
    diam_dec = {}
    coppie_dd_viste = set()
    for n in range(1, 91):
        dd = diametrale_in_decina(n)
        coppia = tuple(sorted((n, dd)))
        if coppia not in coppie_dd_viste:
            coppie_dd_viste.add(coppia)
            diam_dec[f"Diam. in Decina {coppia[0]:02d}-{coppia[1]:02d}"] = list(coppia)
    formazioni["Diametrali in Decina (dist. 5)"] = diam_dec

    # 9. Le 9 Terzine Simmetriche (Distanza 30)
    terzine_simm = {}
    for n in range(1, 31):
        if n <= 10:  # Le 9 terzine simmetriche classiche a passo 30
            n2 = n + 30
            n3 = n + 60
            terzine_simm[f"Terzina Simm. {n:02d}-{n2:02d}-{n3:02d}"] = [n, n2, n3]
    formazioni["Terzine Simmetriche (dist. 30)"] = terzine_simm

    # 10. Le 45 Coppie Complementari a 90
    compl90 = {}
    for n in range(1, 46):
        c = complemento_90(n)
        if n != c:
            compl90[f"Compl. 90 ({n:02d}-{c:02d})"] = [n, c]
    formazioni["Complementari a 90 (44 coppie)"] = compl90

    # 11. I Simmetrici a 91 (Coppie somma 91)
    simm91 = {}
    for n in range(1, 46):
        s = complemento_91(n)
        simm91[f"Simm. 91 ({n:02d}-{s:02d})"] = [n, s]
    formazioni["Simmetrici a 91 (45 coppie)"] = simm91

    return formazioni


class FormazioniClassicheEngine:
    """
    Calcola ritardi attuali, ritardi storici massimi, frequenze e indici di convenienza
    per ciascuna formazione classica su tutte le ruote del Lotto.
    """

    def __init__(self, archivio: ArchivioLotto):
        self.archivio = archivio
        self.dizionario_formazioni = genera_dizionario_formazioni()

    def categorie_disponibili(self) -> List[str]:
        return list(self.dizionario_formazioni.keys())

    def analizza_formazioni(
        self,
        categoria: Optional[str] = None,
        ruota: str = "BA",
        sorte: str = "Estratto",    # "Estratto", "Ambo", "Terno"
        max_concorso_idx: Optional[int] = None
    ) -> List[StatisticaFormazione]:
        """
        Analizza tutte le formazioni di una specifica categoria (o di tutte le categorie)
        su una determinata ruota (o su TUTTE le ruote) per una determinata sorte.
        """
        tot_est = len(self.archivio)
        if tot_est == 0:
            return []

        end_idx = tot_est - 1 if max_concorso_idx is None else max(0, min(tot_est - 1, max_concorso_idx))
        r_target = "ALL" if str(ruota).upper() == "ALL" else (normalize_ruota(ruota) or "BA")
        min_vinti = 1 if sorte == "Estratto" else (2 if sorte == "Ambo" else 3)

        # Seleziona le categorie da analizzare
        if categoria and categoria in self.dizionario_formazioni:
            cats = [categoria]
        else:
            cats = list(self.dizionario_formazioni.keys())

        risultati: List[StatisticaFormazione] = []

        # Pre-estrae le estrazioni rilevanti come set per ricerche velocissime
        estrazioni_target: List[Tuple[int, date, Set[int]]] = []
        for i in range(end_idx + 1):
            est = self.archivio[i]
            if r_target == "ALL":
                # Unione di tutte le ruote
                tutti_estratti = set()
                for ru in RUOTE_STANDARD:
                    tutti_estratti.update(est.get_numeri(ru))
                estrazioni_target.append((est.id_concorso, est.data, tutti_estratti))
            else:
                estrazioni_target.append((est.id_concorso, est.data, set(est.get_numeri(r_target))))

        n_est = len(estrazioni_target)

        for cat_nome in cats:
            gruppo = self.dizionario_formazioni[cat_nome]

            for nome_formazione, numeri in gruppo.items():
                set_formazione = set(numeri)
                frequenza = 0
                ritardo_attuale = 0
                ritardo_massimo = 0
                ritardo_corrente = 0
                data_ultimo: Optional[date] = None
                id_conc_ultimo: Optional[int] = None
                nums_ultimo: List[int] = []

                # Scansione cronologica per calcolare frequenza, ritardo max e attuale
                for id_conc, d_est, estratti_est in estrazioni_target:
                    presi = set_formazione.intersection(estratti_est)
                    if len(presi) >= min_vinti:
                        # Esito positivo
                        frequenza += 1
                        ritardo_massimo = max(ritardo_massimo, ritardo_corrente)
                        ritardo_corrente = 0
                        data_ultimo = d_est
                        id_conc_ultimo = id_conc
                        nums_ultimo = sorted(list(presi))
                    else:
                        ritardo_corrente += 1

                ritardo_attuale = ritardo_corrente
                ritardo_massimo = max(ritardo_massimo, ritardo_attuale)

                indice_rs = (ritardo_attuale / ritardo_massimo) if ritardo_massimo > 0 else 0.0

                stat = StatisticaFormazione(
                    categoria=cat_nome,
                    nome=nome_formazione,
                    numeri=numeri,
                    quantita_numeri=len(numeri),
                    ruota=r_target,
                    sorte=sorte,
                    frequenza=frequenza,
                    ritardo_attuale=ritardo_attuale,
                    ritardo_massimo=ritardo_massimo,
                    indice_rs=round(indice_rs, 3),
                    data_ultimo_esito=data_ultimo,
                    id_concorso_ultimo_esito=id_conc_ultimo,
                    numeri_ultimo_esito=nums_ultimo
                )
                risultati.append(stat)

        # Ordina per ritardo attuale decrescente di default
        risultati.sort(key=lambda s: s.ritardo_attuale, reverse=True)
        return risultati
