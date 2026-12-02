"""
engines/spy_numbers.py
Motore per l'analisi statistica dei Numeri Spia e Ambi Spia nelle estrazioni del Lotto.
Calcola frequenze, colpo medio, ritardi e percentuale di sortita nei successivi N colpi.
"""

from dataclasses import dataclass, field
from datetime import date
from typing import List, Dict, Tuple, Optional
from core.models import ArchivioLotto, Estrazione, RUOTE_STANDARD, normalize_ruota


@dataclass
class OccorrenzaSpia:
    """Rappresenta una singola sortita storica della spia."""
    id_concorso: int
    data: date
    ruota: str
    posizione: int  # 1..5
    colpi_disponibili: int
    esiti_colpi: List[Tuple[int, List[int]]] = field(default_factory=list) # lista di (colpo_1_to_N, estratti_usciti)


@dataclass
class StatisticaNumeroUscito:
    """Statistica aggregata di un numero uscito dopo la spia."""
    numero: int
    presenze_totali: int = 0
    casi_positivi: int = 0          # Numero di eventi spia in cui è uscito almeno una volta
    percentuale_esito: float = 0.0  # (casi_positivi / totale_eventi_valutati) * 100
    colpo_medio: float = 0.0        # Media del colpo di prima sortita
    ritardo_attuale: int = 0        # Estrazioni trascorse dall'ultima sortita in assoluto


@dataclass
class StatisticaAmboUscito:
    """Statistica aggregata di un ambo uscito dopo la spia."""
    ambo: Tuple[int, int]
    presenze_totali: int = 0
    casi_positivi: int = 0
    percentuale_esito: float = 0.0
    colpo_medio: float = 0.0


@dataclass
class RisultatoAnalisiSpia:
    """Riepilogo completo dell'analisi di un numero o ambo spia."""
    spia: str                         # es. "90" oppure "10-20"
    ruota_spia: str
    ruote_controllo: List[str]
    posizione_richiesta: Optional[int]
    colpi_finestra: int
    totale_casi_trovati: int
    totale_casi_valutati: int         # Esclusi quelli troppo recenti (< colpi_finestra)
    occorrenze: List[OccorrenzaSpia]
    classifica_ambate: List[StatisticaNumeroUscito]
    classifica_ambi: List[StatisticaAmboUscito]


class SpyNumbersEngine:
    """
    Motore analitico per numeri spia ed ambi spia con calcolo esiti su N colpi successivi.
    """

    def __init__(self, archivio: ArchivioLotto):
        self.archivio = archivio

    def analizza_spia(
        self,
        numero_spia: int,
        ruota_spia: str,
        ruote_controllo: Optional[List[str]] = None,
        posizione: Optional[int] = None,
        colpi: int = 9,
        start_idx: int = 0,
        end_idx: Optional[int] = None
    ) -> RisultatoAnalisiSpia:
        """
        Esegue l'analisi statistica su un singolo numero spia (1..90).
        """
        r_spia = normalize_ruota(ruota_spia) or "BA"
        r_ctrl = [normalize_ruota(r) for r in (ruote_controllo or [r_spia]) if normalize_ruota(r)]
        max_idx = end_idx if end_idx is not None else len(self.archivio) - 1

        # Trova tutte le occorrenze della spia nell'intervallo
        occ_list = self.archivio.find_occurrences(
            num=numero_spia,
            ruote=[r_spia],
            posizione=posizione,
            start_idx=start_idx,
            end_idx=max_idx
        )

        occorrenze_dettaglio: List[OccorrenzaSpia] = []
        # Conteggi per ciascun numero 1..90
        # presenze totali (quante volte è uscito complessivamente)
        presenze_map = {n: 0 for n in range(1, 91)}
        # casi positivi (quante volte è uscito almeno 1 volta nel ciclo di N colpi)
        casi_positivi_map = {n: 0 for n in range(1, 91)}
        # lista dei primi colpi di sortita per calcolo colpo medio
        primo_colpo_map: Dict[int, List[int]] = {n: [] for n in range(1, 91)}

        # Conteggi per ambi
        ambi_presenze: Dict[Tuple[int, int], int] = {}
        ambi_casi_pos: Dict[Tuple[int, int], int] = {}
        ambi_primo_colpo: Dict[Tuple[int, int], List[int]] = {}

        totale_valutati = 0

        for est_idx, ruota_found, pos_found in occ_list:
            est_base = self.archivio[est_idx]
            subseq = self.archivio.get_subsequent_extractions(est_idx, colpi)
            colpi_effettivi = len(subseq)

            occ_item = OccorrenzaSpia(
                id_concorso=est_base.id_concorso,
                data=est_base.data,
                ruota=ruota_found,
                posizione=pos_found,
                colpi_disponibili=colpi_effettivi
            )

            # Se non ci sono colpi futuri a sufficienza (es. fine archivio), registriamo comunque l'evento
            if colpi_effettivi == 0:
                occorrenze_dettaglio.append(occ_item)
                continue

            totale_valutati += 1
            numeri_visti_in_questo_caso: Set[int] = set()
            ambi_visti_in_questo_caso: Set[Tuple[int, int]] = set()

            for colpo_num, est_sub in enumerate(subseq, 1):
                estratti_ruote_ctrl: List[int] = []
                for rc in r_ctrl:
                    nums_rc = est_sub.get_numeri(rc)
                    estratti_ruote_ctrl.extend(nums_rc)

                    # Controlla ambi usciti su questa singola ruota di controllo
                    for ia in range(len(nums_rc)):
                        for ib in range(ia + 1, len(nums_rc)):
                            pair = tuple(sorted([nums_rc[ia], nums_rc[ib]]))
                            ambi_presenze[pair] = ambi_presenze.get(pair, 0) + 1
                            if pair not in ambi_visti_in_questo_caso:
                                ambi_visti_in_questo_caso.add(pair)
                                ambi_casi_pos[pair] = ambi_casi_pos.get(pair, 0) + 1
                                if pair not in ambi_primo_colpo:
                                    ambi_primo_colpo[pair] = []
                                ambi_primo_colpo[pair].append(colpo_num)

                occ_item.esiti_colpi.append((colpo_num, estratti_ruote_ctrl))

                for n in estratti_ruote_ctrl:
                    presenze_map[n] += 1
                    if n not in numeri_visti_in_questo_caso:
                        numeri_visti_in_questo_caso.add(n)
                        casi_positivi_map[n] += 1
                        primo_colpo_map[n].append(colpo_num)

            occorrenze_dettaglio.append(occ_item)

        # Calcola ritardo attuale per ciascun numero 1..90
        ritardi_attuali = self._calcola_ritardi_attuali(r_ctrl)

        # Costruisce classifica ambate
        classifica_ambate: List[StatisticaNumeroUscito] = []
        for n in range(1, 91):
            tot_pos = casi_positivi_map[n]
            pct = (tot_pos / totale_valutati * 100.0) if totale_valutati > 0 else 0.0
            colpi_list = primo_colpo_map[n]
            c_medio = (sum(colpi_list) / len(colpi_list)) if colpi_list else 0.0

            classifica_ambate.append(
                StatisticaNumeroUscito(
                    numero=n,
                    presenze_totali=presenze_map[n],
                    casi_positivi=tot_pos,
                    percentuale_esito=round(pct, 2),
                    colpo_medio=round(c_medio, 2),
                    ritardo_attuale=ritardi_attuali.get(n, 0)
                )
            )

        # Ordina per casi positivi decrescenti, poi frequenza, poi ritardo
        classifica_ambate.sort(key=lambda x: (x.casi_positivi, x.presenze_totali, -x.colpo_medio), reverse=True)

        # Costruisce classifica ambi (top 50)
        classifica_ambi: List[StatisticaAmboUscito] = []
        for pair, tot_pos in ambi_casi_pos.items():
            pct = (tot_pos / totale_valutati * 100.0) if totale_valutati > 0 else 0.0
            colpi_list = ambi_primo_colpo.get(pair, [])
            c_medio = (sum(colpi_list) / len(colpi_list)) if colpi_list else 0.0

            classifica_ambi.append(
                StatisticaAmboUscito(
                    ambo=pair,
                    presenze_totali=ambi_presenze.get(pair, 0),
                    casi_positivi=tot_pos,
                    percentuale_esito=round(pct, 2),
                    colpo_medio=round(c_medio, 2)
                )
            )

        classifica_ambi.sort(key=lambda x: (x.casi_positivi, x.presenze_totali), reverse=True)

        return RisultatoAnalisiSpia(
            spia=str(numero_spia),
            ruota_spia=r_spia,
            ruote_controllo=r_ctrl,
            posizione_richiesta=posizione,
            colpi_finestra=colpi,
            totale_casi_trovati=len(occ_list),
            totale_casi_valutati=totale_valutati,
            occorrenze=occorrenze_dettaglio,
            classifica_ambate=classifica_ambate,
            classifica_ambi=classifica_ambi[:50]
        )

    def analizza_ambo_spia(
        self,
        n1: int,
        n2: int,
        ruota_spia: str,
        ruote_controllo: Optional[List[str]] = None,
        colpi: int = 9,
        start_idx: int = 0,
        end_idx: Optional[int] = None
    ) -> RisultatoAnalisiSpia:
        """
        Esegue l'analisi statistica quando la spia è un ambo (n1, n2 sulla stessa ruota).
        """
        r_spia = normalize_ruota(ruota_spia) or "BA"
        r_ctrl = [normalize_ruota(r) for r in (ruote_controllo or [r_spia]) if normalize_ruota(r)]
        max_idx = end_idx if end_idx is not None else len(self.archivio) - 1

        pair_occ = self.archivio.find_pair_occurrences(n1, n2, ruote=[r_spia], start_idx=start_idx, end_idx=max_idx)

        occorrenze_dettaglio: List[OccorrenzaSpia] = []
        presenze_map = {n: 0 for n in range(1, 91)}
        casi_positivi_map = {n: 0 for n in range(1, 91)}
        primo_colpo_map: Dict[int, List[int]] = {n: [] for n in range(1, 91)}
        totale_valutati = 0

        for est_idx, ruota_found in pair_occ:
            est_base = self.archivio[est_idx]
            subseq = self.archivio.get_subsequent_extractions(est_idx, colpi)
            colpi_effettivi = len(subseq)

            occ_item = OccorrenzaSpia(
                id_concorso=est_base.id_concorso,
                data=est_base.data,
                ruota=ruota_found,
                posizione=0,  # Ambo copre due posizioni
                colpi_disponibili=colpi_effettivi
            )

            if colpi_effettivi == 0:
                occorrenze_dettaglio.append(occ_item)
                continue

            totale_valutati += 1
            visti_in_caso: Set[int] = set()

            for colpo_num, est_sub in enumerate(subseq, 1):
                estratti_ruote_ctrl: List[int] = []
                for rc in r_ctrl:
                    estratti_ruote_ctrl.extend(est_sub.get_numeri(rc))

                occ_item.esiti_colpi.append((colpo_num, estratti_ruote_ctrl))

                for n in estratti_ruote_ctrl:
                    presenze_map[n] += 1
                    if n not in visti_in_caso:
                        visti_in_caso.add(n)
                        casi_positivi_map[n] += 1
                        primo_colpo_map[n].append(colpo_num)

            occorrenze_dettaglio.append(occ_item)

        ritardi_attuali = self._calcola_ritardi_attuali(r_ctrl)

        classifica_ambate: List[StatisticaNumeroUscito] = []
        for n in range(1, 91):
            tot_pos = casi_positivi_map[n]
            pct = (tot_pos / totale_valutati * 100.0) if totale_valutati > 0 else 0.0
            colpi_list = primo_colpo_map[n]
            c_medio = (sum(colpi_list) / len(colpi_list)) if colpi_list else 0.0

            classifica_ambate.append(
                StatisticaNumeroUscito(
                    numero=n,
                    presenze_totali=presenze_map[n],
                    casi_positivi=tot_pos,
                    percentuale_esito=round(pct, 2),
                    colpo_medio=round(c_medio, 2),
                    ritardo_attuale=ritardi_attuali.get(n, 0)
                )
            )

        classifica_ambate.sort(key=lambda x: (x.casi_positivi, x.presenze_totali, -x.colpo_medio), reverse=True)

        return RisultatoAnalisiSpia(
            spia=f"{min(n1, n2)}-{max(n1, n2)}",
            ruota_spia=r_spia,
            ruote_controllo=r_ctrl,
            posizione_richiesta=None,
            colpi_finestra=colpi,
            totale_casi_trovati=len(pair_occ),
            totale_casi_valutati=totale_valutati,
            occorrenze=occorrenze_dettaglio,
            classifica_ambate=classifica_ambate,
            classifica_ambi=[]
        )

    def _calcola_ritardi_attuali(self, ruote_ctrl: List[str]) -> Dict[int, int]:
        """Calcola quante estrazioni sono passate dall'ultima sortita per ciascun numero 1..90."""
        ritardi = {n: len(self.archivio) for n in range(1, 91)}
        total = len(self.archivio)

        for n in range(1, 91):
            # Cerca l'ultima occorrenza
            for idx in range(total - 1, -1, -1):
                est = self.archivio[idx]
                found = False
                for r in ruote_ctrl:
                    if n in est.get_numeri(r):
                        ritardi[n] = (total - 1) - idx
                        found = True
                        break
                if found:
                    break

        return ritardi
