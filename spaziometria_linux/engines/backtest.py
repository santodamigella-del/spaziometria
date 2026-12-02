"""
engines/backtest.py
Motore di simulazione storica (Backtest) e calcolo delle statistiche globali dell'archivio
(frequenze, ritardi attuali, ritardi massimi storici, presenze per posizione).
"""

from dataclasses import dataclass, field
from datetime import date
from typing import List, Dict, Tuple, Optional, Any
from core.models import ArchivioLotto, Estrazione, EsitoColpo, RUOTE_STANDARD, normalize_ruota
from .formulas_sums import RegolaSommativa, PrevisioneFormula


@dataclass
class DettaglioCasoBacktest:
    """Rappresenta l'esito di un singolo caso testato."""
    id_concorso: int
    data: date
    ruote_gioco: List[str]
    ambata: int
    abbinamenti: List[int]
    esito: EsitoColpo


@dataclass
class ReportBacktest:
    """Riepilogo analitico aggregato dei risultati del backtest."""
    nome_regola: str
    colpi_valutati: int
    totale_casi: int = 0
    casi_positivi: int = 0
    casi_negativi: int = 0
    casi_in_corso: int = 0
    percentuale_successo: float = 0.0
    colpo_medio: float = 0.0
    max_streak_positivi: int = 0
    max_streak_negativi: int = 0
    casi: List[DettaglioCasoBacktest] = field(default_factory=list)


@dataclass
class StatisticaNumeroArchivio:
    """Statistica di base di un singolo numero su una ruota."""
    numero: int
    frequenza: int = 0
    ritardo_attuale: int = 0
    ritardo_massimo: int = 0
    sortite_per_posizione: List[int] = field(default_factory=lambda: [0, 0, 0, 0, 0]) # 1°..5°


class BacktestEngine:
    """
    Esegue retro-test storici su regole sommative e pronostici.
    """

    def __init__(self, archivio: ArchivioLotto):
        self.archivio = archivio

    def esegui_backtest_regola(
        self,
        regola: RegolaSommativa,
        colpi: int = 9,
        start_idx: int = 0,
        end_idx: Optional[int] = None
    ) -> ReportBacktest:
        """
        Simula l'applicazione della regola sommativa lungo l'arco storico selezionato.
        """
        max_idx = end_idx if end_idx is not None else len(self.archivio) - 1
        casi: List[DettaglioCasoBacktest] = []

        colpi_sortita_list: List[int] = []
        cur_pos_streak = 0
        cur_neg_streak = 0
        max_pos_streak = 0
        max_neg_streak = 0

        casi_valutati = 0
        casi_pos = 0
        casi_neg = 0
        casi_in_corso = 0

        for idx in range(start_idx, max_idx + 1):
            est = self.archivio[idx]
            prev = regola.applica(est)
            if not prev:
                continue

            subseq = self.archivio.get_subsequent_extractions(idx, colpi)
            colpi_effettivi = len(subseq)

            dettaglio = DettaglioCasoBacktest(
                id_concorso=est.id_concorso,
                data=est.data,
                ruote_gioco=prev.ruote_gioco,
                ambata=prev.ambata,
                abbinamenti=prev.abbinamenti,
                esito=EsitoColpo(positivo=False)
            )

            if colpi_effettivi == 0:
                dettaglio.esito = EsitoColpo(positivo=False, tipo_sortita="In corso")
                casi_in_corso += 1
                casi.append(dettaglio)
                continue

            # Verifica sortita nei successivi colpi
            target_ambata = {prev.ambata}
            target_abbinamenti = set(prev.abbinamenti)
            tutti_pronosticati = target_ambata.union(target_abbinamenti)

            esito_trovato = False
            for colpo_num, est_sub in enumerate(subseq, 1):
                for r in prev.ruote_gioco:
                    estratti_ruota = set(est_sub.get_numeri(r))

                    # Verifica Ambo (ambata + abbinamento o 2 abbinamenti)
                    presi_tot = tutti_pronosticati.intersection(estratti_ruota)
                    if len(presi_tot) >= 2:
                        dettaglio.esito = EsitoColpo(
                            positivo=True,
                            colpo=colpo_num,
                            data_esito=est_sub.data,
                            ruota_esito=r,
                            numeri_usciti=sorted(list(presi_tot)),
                            tipo_sortita="Ambo"
                        )
                        esito_trovato = True
                        break

                    # Verifica Ambata
                    if prev.ambata in estratti_ruota:
                        dettaglio.esito = EsitoColpo(
                            positivo=True,
                            colpo=colpo_num,
                            data_esito=est_sub.data,
                            ruota_esito=r,
                            numeri_usciti=[prev.ambata],
                            tipo_sortita="Ambata"
                        )
                        esito_trovato = True
                        break

                if esito_trovato:
                    break

            if not esito_trovato:
                if colpi_effettivi < colpi:
                    dettaglio.esito = EsitoColpo(positivo=False, tipo_sortita="In corso")
                    casi_in_corso += 1
                else:
                    dettaglio.esito = EsitoColpo(positivo=False, tipo_sortita="Negativo")
                    casi_neg += 1
                    casi_valutati += 1
                    cur_neg_streak += 1
                    cur_pos_streak = 0
                    max_neg_streak = max(max_neg_streak, cur_neg_streak)
            else:
                casi_pos += 1
                casi_valutati += 1
                colpi_sortita_list.append(dettaglio.esito.colpo or 1)
                cur_pos_streak += 1
                cur_neg_streak = 0
                max_pos_streak = max(max_pos_streak, cur_pos_streak)

            casi.append(dettaglio)

        pct = (casi_pos / casi_valutati * 100.0) if casi_valutati > 0 else 0.0
        c_medio = (sum(colpi_sortita_list) / len(colpi_sortita_list)) if colpi_sortita_list else 0.0

        return ReportBacktest(
            nome_regola=regola.nome,
            colpi_valutati=colpi,
            totale_casi=len(casi),
            casi_positivi=casi_pos,
            casi_negativi=casi_neg,
            casi_in_corso=casi_in_corso,
            percentuale_successo=round(pct, 2),
            colpo_medio=round(c_medio, 2),
            max_streak_positivi=max_pos_streak,
            max_streak_negativi=max_neg_streak,
            casi=casi
        )


class StatisticheArchivioEngine:
    """
    Calcola rapidamente frequenze, ritardi attuali, ritardi storici massimi
    e distribuzione delle sortite per posizione estrattiva (1°..5°).
    """

    def __init__(self, archivio: ArchivioLotto):
        self.archivio = archivio

    def calcola_statistiche_ruota(self, ruota: str) -> List[StatisticaNumeroArchivio]:
        """
        Calcola statistiche per tutti i numeri 1..90 su una data ruota.
        """
        r_norm = normalize_ruota(ruota) or "BA"
        tot_est = len(self.archivio)

        stats = [
            StatisticaNumeroArchivio(
                numero=n,
                frequenza=0,
                ritardo_attuale=tot_est,
                ritardo_massimo=0,
                sortite_per_posizione=[0, 0, 0, 0, 0]
            )
            for n in range(1, 91)
        ]

        if tot_est == 0:
            return stats

        # Scansione cronologica per calcolare ritardi massimi e attuali
        ultimo_indice_sortita = {n: -1 for n in range(1, 91)}

        for idx, est in enumerate(self.archivio.estrazioni):
            nums = est.get_numeri(r_norm)
            for pos_0, n in enumerate(nums):
                st = stats[n - 1]
                st.frequenza += 1
                st.sortite_per_posizione[pos_0] += 1

                # Ritardo storico tra la sortita precedente e questa
                prev_idx = ultimo_indice_sortita[n]
                rit = idx if prev_idx == -1 else (idx - prev_idx - 1)
                if rit > st.ritardo_massimo:
                    st.ritardo_massimo = rit

                ultimo_indice_sortita[n] = idx

        # Calcolo ritardo attuale e verifica se supera il max storico
        for n in range(1, 91):
            st = stats[n - 1]
            last_idx = ultimo_indice_sortita[n]
            if last_idx == -1:
                st.ritardo_attuale = tot_est
                st.ritardo_massimo = tot_est
            else:
                st.ritardo_attuale = (tot_est - 1) - last_idx
                if st.ritardo_attuale > st.ritardo_massimo:
                    st.ritardo_massimo = st.ritardo_attuale

        return stats
