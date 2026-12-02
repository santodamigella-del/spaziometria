"""
engines/tabellone_analitico.py
Motore analitico per il calcolo del Tabellone Analitico e dei Sincronismi del Lotto,
ispirato alla celebre funzione di Spaziometria (LuigiB).
"""

from dataclasses import dataclass, field
from datetime import date
from typing import List, Dict, Optional, Tuple, Set
from core.models import ArchivioLotto, RUOTE_STANDARD, RUOTE_NOMI, normalize_ruota


@dataclass
class NumeroTabellone:
    """Singolo numero presente nel Tabellone Analitico."""
    numero: int
    posizione: int          # 1..5 posizione di estrazione originale
    ruota: str
    ritardo: int
    id_concorso: int
    data_concorso: date
    is_sincrono: bool = False
    grado_sincronismo: int = 1   # 2 = ambo sincrono, 3 = terna sincrona, etc.


@dataclass
class RigaTabelloneRuota:
    """Riga del tabellone analitico per una singola ruota a un dato ritardo."""
    ritardo: int
    id_concorso: int
    data_concorso: date
    ruota: str
    numeri_posizioni: List[Optional[int]]   # 5 posizioni (1..5), None se il numero è già caduto
    numeri_vivi: List[int]                  # Numeri ancora presenti (non caduti)
    quantita_vivi: int                      # Da 1 a 5 (se >= 2 è sincronismo)
    is_sincrono: bool = False


@dataclass
class Sincronismo:
    """Rappresenta una formazione sincrona rimasta integra a un dato ritardo."""
    ruota: str
    ritardo: int
    id_concorso: int
    data_concorso: date
    numeri: List[int]
    tipo: str               # "Ambo Sincrono", "Terna Sincrona", "Quaterna Sincrona", "Cinquina Sincrona"
    posizioni: List[int]


@dataclass
class TabelloneRuotaCompleto:
    """Tabellone Analitico completo per una singola ruota."""
    ruota: str
    id_concorso_rif: int
    data_rif: date
    righe: List[RigaTabelloneRuota] = field(default_factory=list)
    sincronismi: List[Sincronismo] = field(default_factory=list)
    distribuzione_fasce: Dict[str, int] = field(default_factory=dict)
    max_ritardo: int = 0
    totale_numeri_posizionati: int = 0


@dataclass
class RisultatoTabelloneAnalitico:
    """Risultato globale del Tabellone Analitico (multi-ruota o singola)."""
    id_concorso_rif: int
    data_rif: date
    indice_concorso_rif: int
    tabelloni_ruote: Dict[str, TabelloneRuotaCompleto] = field(default_factory=dict)
    tutti_sincronismi: List[Sincronismo] = field(default_factory=list)
    isocronie: List[Dict] = field(default_factory=list)


class TabelloneAnaliticoEngine:
    """
    Calcola il Tabellone Analitico del Lotto fino a qualsiasi concorso storico.
    Nel tabellone analitico ogni numero (da 1 a 90) su ogni ruota compare esattamente
    una sola volta, posizionato nella riga corrispondente al suo ritardo attuale.
    """

    def __init__(self, archivio: ArchivioLotto):
        self.archivio = archivio

    def calcola_tabellone(
        self,
        id_concorso_o_idx: Optional[int] = None,
        ruote: Optional[List[str]] = None
    ) -> RisultatoTabelloneAnalitico:
        """
        Calcola il Tabellone Analitico di riferimento.
        Se id_concorso_o_idx è None, usa l'ultima estrazione dell'archivio.
        """
        tot_est = len(self.archivio)
        if tot_est == 0:
            raise ValueError("Archivio estrazioni vuoto.")

        # Determina indice di riferimento
        if id_concorso_o_idx is None:
            ref_idx = tot_est - 1
        elif id_concorso_o_idx >= 1000:
            # Ricerca per id_concorso
            ref_idx = tot_est - 1
            for i, est in enumerate(self.archivio.estrazioni):
                if est.id_concorso == id_concorso_o_idx:
                    ref_idx = i
                    break
        else:
            ref_idx = max(0, min(tot_est - 1, id_concorso_o_idx))

        est_rif = self.archivio[ref_idx]
        lista_ruote = [normalize_ruota(r) for r in (ruote or RUOTE_STANDARD) if normalize_ruota(r)]

        risultato = RisultatoTabelloneAnalitico(
            id_concorso_rif=est_rif.id_concorso,
            data_rif=est_rif.data,
            indice_concorso_rif=ref_idx
        )

        tutti_sincronismi: List[Sincronismo] = []

        # Elabora ciascuna ruota
        for r in lista_ruote:
            tab_r = self._calcola_tabellone_singola_ruota(ref_idx, r)
            risultato.tabelloni_ruote[r] = tab_r
            tutti_sincronismi.extend(tab_r.sincronismi)

        # Ordina tutti i sincronismi per ritardo decrescente
        tutti_sincronismi.sort(key=lambda s: s.ritardo, reverse=True)
        risultato.tutti_sincronismi = tutti_sincronismi

        # Calcola le Isocronie tra ruote (stesso ritardo su ruote diverse con sincronismo o singoli)
        risultato.isocronie = self._calcola_isocronie(risultato.tabelloni_ruote)

        return risultato

    def _calcola_tabellone_singola_ruota(
        self,
        ref_idx: int,
        ruota: str
    ) -> TabelloneRuotaCompleto:
        """Calcola la cascata del tabellone analitico per una ruota specifica."""
        est_rif = self.archivio[ref_idx]
        tab = TabelloneRuotaCompleto(
            ruota=ruota,
            id_concorso_rif=est_rif.id_concorso,
            data_rif=est_rif.data
        )

        rimasti: Set[int] = set(range(1, 91))
        righe: List[RigaTabelloneRuota] = []
        sincronismi: List[Sincronismo] = []

        fasce = {
            "0-18": 0,
            "19-36": 0,
            "37-54": 0,
            "55-72": 0,
            "73-90": 0,
            ">90": 0
        }

        max_ritardo = 0

        # Scansione a ritroso dall'estrazione di riferimento
        for i in range(ref_idx, -1, -1):
            if not rimasti:
                break

            est = self.archivio[i]
            ritardo = ref_idx - i
            numeri_ruota = list(est.get_numeri(ruota))

            numeri_pos: List[Optional[int]] = [None] * 5
            vivi: List[int] = []
            pos_vive: List[int] = []

            for pos, n in enumerate(numeri_ruota, 1):
                if n in rimasti:
                    numeri_pos[pos - 1] = n
                    vivi.append(n)
                    pos_vive.append(pos)
                    rimasti.remove(n)

            if vivi:
                max_ritardo = max(max_ritardo, ritardo)
                is_sinc = len(vivi) >= 2

                # Aggiorna fasce di ritardo
                if ritardo <= 18:
                    fasce["0-18"] += len(vivi)
                elif ritardo <= 36:
                    fasce["19-36"] += len(vivi)
                elif ritardo <= 54:
                    fasce["37-54"] += len(vivi)
                elif ritardo <= 72:
                    fasce["55-72"] += len(vivi)
                elif ritardo <= 90:
                    fasce["73-90"] += len(vivi)
                else:
                    fasce[">90"] += len(vivi)

                riga = RigaTabelloneRuota(
                    ritardo=ritardo,
                    id_concorso=est.id_concorso,
                    data_concorso=est.data,
                    ruota=ruota,
                    numeri_posizioni=numeri_pos,
                    numeri_vivi=vivi,
                    quantita_vivi=len(vivi),
                    is_sincrono=is_sinc
                )
                righe.append(riga)

                if is_sinc:
                    tipi_sinc = {
                        2: "Ambo Sincrono",
                        3: "Terna Sincrona",
                        4: "Quaterna Sincrona",
                        5: "Cinquina Sincrona"
                    }
                    sincronismi.append(Sincronismo(
                        ruota=ruota,
                        ritardo=ritardo,
                        id_concorso=est.id_concorso,
                        data_concorso=est.data,
                        numeri=vivi,
                        tipo=tipi_sinc.get(len(vivi), f"Sincrono {len(vivi)}"),
                        posizioni=pos_vive
                    ))

        tab.righe = righe
        tab.sincronismi = sincronismi
        tab.distribuzione_fasce = fasce
        tab.max_ritardo = max_ritardo
        tab.totale_numeri_posizionati = 90 - len(rimasti)

        return tab

    def _calcola_isocronie(
        self,
        tabelloni: Dict[str, TabelloneRuotaCompleto]
    ) -> List[Dict]:
        """Trova combinazioni con identico ritardo su ruote diverse."""
        mappa_ritardi: Dict[int, List[Tuple[str, List[int]]]] = {}

        for r, tab in tabelloni.items():
            for riga in tab.righe:
                if riga.ritardo > 0:  # Escludi ritardo 0 (estrazione appena avvenuta)
                    if riga.ritardo not in mappa_ritardi:
                        mappa_ritardi[riga.ritardo] = []
                    mappa_ritardi[riga.ritardo].append((r, riga.numeri_vivi))

        isocronie: List[Dict] = []
        for rit, presenze in mappa_ritardi.items():
            if len(presenze) >= 2:
                tot_numeri = sum(len(nums) for _, nums in presenze)
                isocronie.append({
                    "ritardo": rit,
                    "ruote": [r for r, _ in presenze],
                    "totale_numeri": tot_numeri,
                    "dettaglio": presenze
                })

        # Ordina per ritardo decrescente
        isocronie.sort(key=lambda x: x["ritardo"], reverse=True)
        return isocronie
