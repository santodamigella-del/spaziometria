"""
engines/spy_technique.py
Motore per la Tecnica Avanzata sui Numeri Spia con approccio Ciclometrico e Intelligenza Artificiale
(Rilevamento Pattern Anomali, Z-Score, Punteggio Composito e Configurazione da 5 a 10 Numeri).
"""

import math
from dataclasses import dataclass, field
from datetime import date
from typing import List, Dict, Tuple, Optional, Set
from core.models import ArchivioLotto, Estrazione, EsitoColpo, RUOTE_STANDARD, normalize_ruota
from core.math_utils import (
    fuori90, distanza_ciclometrica, figura, cadenza, decina,
    vertibile, diametrale, diametrale_in_decina, complemento_90, complemento_91
)


@dataclass
class NumeroSceltoDettaglio:
    """Rappresenta uno dei 5-10 numeri selezionati dall'algoritmo con i dettagli del punteggio."""
    numero: int
    score_totale: float
    score_frequenza: float
    score_ciclometria: float
    score_ia_anomalia: float
    presenze: int
    casi_positivi: int
    relazione_ciclometrica: str
    z_score_anomalia: float


@dataclass
class CasoTecnicaDettaglio:
    """Rappresenta un singolo evento storico della spia con il relativo esito sui 5..10 numeri."""
    id_concorso: int
    data_spia: date
    ruota_spia: str
    ruote_gioco: List[str]
    numeri_in_gioco: List[int]
    esito: EsitoColpo
    colpi_valutati: int
    # Dettaglio estratti per ciascun colpo: lista di (colpo_num, concorso_id, data, ruota, estratti_usciti)
    estrazioni_colpi: List[Tuple[int, int, date, str, List[int]]] = field(default_factory=list)


@dataclass
class RisultatoTecnicaSpieIA:
    """Riepilogo globale della tecnica su spie con statistiche e quadro colorato."""
    numero_spia: int
    ruota_spia: str
    ruote_gioco: List[str]
    data_inizio: date
    data_fine: date
    colpi_gioco: int
    k_numeri: int                         # Da 5 a 10 numeri scelti
    numeri_consigliati: List[NumeroSceltoDettaglio]
    totale_casi: int = 0
    casi_positivi: int = 0
    casi_negativi: int = 0
    casi_in_corso: int = 0
    percentuale_successo: float = 0.0
    colpo_medio: float = 0.0
    vincite_ambata: int = 0
    vincite_ambo: int = 0
    vincite_terno: int = 0
    casi: List[CasoTecnicaDettaglio] = field(default_factory=list)


@dataclass
class RisultatoVerifica2Tempi:
    """
    Rappresenta l'analisi a 2 Tempi:
    Tempo 1: Studio Storico per ricavare i 5-10 numeri consigliati (es. 2015-2024).
    Tempo 2: Verifica Attendibilità della previsione fuori campione (es. 2025-2026).
    """
    risultato_studio_t1: RisultatoTecnicaSpieIA
    periodo_studio: Tuple[date, date]
    periodo_verifica: Tuple[date, date]
    totale_casi_t2: int = 0
    casi_positivi_t2: int = 0
    casi_negativi_t2: int = 0
    casi_in_corso_t2: int = 0
    percentuale_attendibilita_t2: float = 0.0
    colpo_medio_t2: float = 0.0
    vincite_ambata_t2: int = 0
    vincite_ambo_t2: int = 0
    vincite_terno_t2: int = 0
    casi_t2: List[CasoTecnicaDettaglio] = field(default_factory=list)
    giudizio_attendibilita: str = "Non Valutabile"


class TecnicaSpieIAEngine:
    """
    Motore analitico avanzato per l'elaborazione della Tecnica su Spie
    basata su Frequenza, Ciclometria e Rilevamento Pattern Anomali (IA).
    """

    def __init__(self, archivio: ArchivioLotto):
        self.archivio = archivio

    def elabora_tecnica(
        self,
        numero_spia: int,
        ruota_spia: str,
        ruote_gioco: Optional[List[str]] = None,
        data_inizio: Optional[date] = None,
        data_fine: Optional[date] = None,
        colpi: int = 9,
        k_numeri: int = 5,
        peso_frequenza: float = 0.40,
        peso_ciclometria: float = 0.35,
        peso_ia: float = 0.25
    ) -> RisultatoTecnicaSpieIA:
        """
        Esegue l'analisi completa della tecnica:
        1. Filtra le estrazioni nell'intervallo temporale specificato
        2. Rileva tutte le sortite della spia
        3. Calcola il ranking di tutti i 90 numeri combinando Frequenza, Ciclometria e Anomaly Score IA
        4. Isola i migliori K numeri (da 5 a 10)
        5. Esegue il backtest retroattivo e genera la mappatura per la colorazione dell'archivio
        """
        r_spia = normalize_ruota(ruota_spia) or "BA"
        r_gioco = [normalize_ruota(r) for r in (ruote_gioco or [r_spia]) if normalize_ruota(r)]
        k_val = max(5, min(10, k_numeri))  # Garanzia range 5..10

        # Determina range di date
        tot_est = len(self.archivio)
        d_min = data_inizio if data_inizio else (self.archivio[0].data if tot_est > 0 else date(1900, 1, 1))
        d_max = data_fine if data_fine else (self.archivio[-1].data if tot_est > 0 else date.today())

        # Trova gli indici corrispondenti al range di date
        start_idx = 0
        end_idx = tot_est - 1
        for i, est in enumerate(self.archivio.estrazioni):
            if est.data >= d_min:
                start_idx = i
                break
        for i in range(tot_est - 1, -1, -1):
            if self.archivio[i].data <= d_max:
                end_idx = i
                break

        # Trova occorrenze della spia nell'intervallo
        occ_spia = self.archivio.find_occurrences(
            num=numero_spia,
            ruote=[r_spia],
            start_idx=start_idx,
            end_idx=end_idx
        )

        # 1. Raccolta dati statistici nei colpi successivi alla spia
        presenze_map = {n: 0 for n in range(1, 91)}
        casi_pos_map = {n: 0 for n in range(1, 91)}
        sortite_early_map = {n: 0 for n in range(1, 91)} # sortite nei primi 3 colpi (clustering IA)
        tot_colpi_osservati = 0
        eventi_valutabili = 0

        for est_idx, _, _ in occ_spia:
            subseq = self.archivio.get_subsequent_extractions(est_idx, colpi)
            if not subseq:
                continue
            eventi_valutabili += 1
            visti_in_questo_caso: Set[int] = set()

            for colpo_num, est_sub in enumerate(subseq, 1):
                tot_colpi_osservati += len(r_gioco)
                for rg in r_gioco:
                    estratti_ruota = est_sub.get_numeri(rg)
                    for n in estratti_ruota:
                        presenze_map[n] += 1
                        if colpo_num <= 3:
                            sortite_early_map[n] += 1
                        if n not in visti_in_questo_caso:
                            visti_in_questo_caso.add(n)
                            casi_pos_map[n] += 1

        # 2. Calcolo dei punteggi per ciascun numero 1..90
        # Parametri modello probabilistico per Pattern Anomali IA (Z-Score)
        p_teorica = 5.0 / 90.0
        n_esperimenti = max(1, tot_colpi_osservati)
        media_teorica = n_esperimenti * p_teorica
        varianza = n_esperimenti * p_teorica * (1.0 - p_teorica)
        std_dev = math.sqrt(max(0.0001, varianza))

        # Relazioni ciclometriche precalcolate rispetto alla spia
        spia_diam = diametrale(numero_spia)
        spia_vert = vertibile(numero_spia)
        spia_diam_dec = diametrale_in_decina(numero_spia)
        spia_comp90 = complemento_90(numero_spia)
        spia_comp91 = complemento_91(numero_spia)
        spia_fig = figura(numero_spia)
        spia_cad = cadenza(numero_spia)

        punteggi_numeri: List[NumeroSceltoDettaglio] = []
        max_presenze = max(presenze_map.values()) if presenze_map else 1
        max_presenze = max(1, max_presenze)

        for n in range(1, 91):
            pres = presenze_map[n]
            casi_p = casi_pos_map[n]

            # A) Score Frequenza [0..100]
            pct_casi = (casi_p / eventi_valutabili * 100.0) if eventi_valutabili > 0 else 0.0
            score_freq = (casi_p / eventi_valutabili * 60.0 + (pres / max_presenze) * 40.0) if eventi_valutabili > 0 else 0.0

            # B) Score Ciclometria [0..100]
            relazioni = []
            score_ciclo_raw = 0.0
            if n == spia_diam:
                score_ciclo_raw += 35.0
                relazioni.append("Diametrale (+45)")
            if n == spia_vert:
                score_ciclo_raw += 25.0
                relazioni.append("Vertibile")
            if n == spia_diam_dec:
                score_ciclo_raw += 20.0
                relazioni.append("Diametrale Decina")
            if n in (spia_comp90, spia_comp91):
                score_ciclo_raw += 15.0
                relazioni.append("Complemento")

            d_spia = distanza_ciclometrica(n, numero_spia)
            if d_spia == 30:
                score_ciclo_raw += 20.0
                relazioni.append("Distanza 30 (Triangolo)")
            elif d_spia == 45 and "Diametrale (+45)" not in relazioni:
                score_ciclo_raw += 20.0
            elif d_spia in (18, 9, 36):
                score_ciclo_raw += 10.0
                relazioni.append(f"Passo Armonico {d_spia}")

            if figura(n) == spia_fig:
                score_ciclo_raw += 8.0
                relazioni.append(f"Stessa Figura {spia_fig}")
            if cadenza(n) == spia_cad:
                score_ciclo_raw += 7.0
                relazioni.append(f"Stessa Cadenza {spia_cad}")

            score_ciclo = min(100.0, score_ciclo_raw)

            # C) Score IA e Pattern Anomali [0..100]
            # Z-Score deviazione anomala
            z_val = (pres - media_teorica) / std_dev
            # Anomalia clustering (uscita veloce nei primi colpi)
            early_ratio = (sortite_early_map[n] / pres) if pres > 0 else 0.0

            # Normalizzazione z-score in 0..100 (z > 2 = anomalia alta)
            z_score_norm = min(100.0, max(0.0, (z_val + 1.0) * 25.0))
            early_norm = min(100.0, early_ratio * 100.0)
            score_ia = (z_score_norm * 0.70) + (early_norm * 0.30)

            # Score Totale Composito
            score_tot = (
                score_freq * peso_frequenza +
                score_ciclo * peso_ciclometria +
                score_ia * peso_ia
            )

            rel_str = " | ".join(relazioni) if relazioni else f"D={d_spia} dalla spia"

            punteggi_numeri.append(
                NumeroSceltoDettaglio(
                    numero=n,
                    score_totale=round(score_tot, 2),
                    score_frequenza=round(score_freq, 2),
                    score_ciclometria=round(score_ciclo, 2),
                    score_ia_anomalia=round(score_ia, 2),
                    presenze=pres,
                    casi_positivi=casi_p,
                    relazione_ciclometrica=rel_str,
                    z_score_anomalia=round(z_val, 2)
                )
            )

        # Ordina per score totale composito decrescente
        punteggi_numeri.sort(key=lambda item: item.score_totale, reverse=True)

        # Seleziona i migliori K numeri da mettere in gioco
        numeri_scelti_top = punteggi_numeri[:k_val]
        set_numeri_scelti = {x.numero for x in numeri_scelti_top}
        lista_numeri_scelti_raw = [x.numero for x in numeri_scelti_top]

        # 3. Esecuzione del Backtest puntuale su tutti i casi storici
        casi_dettagliati: List[CasoTecnicaDettaglio] = []
        casi_vinti = 0
        casi_persi = 0
        casi_in_corso = 0
        somma_colpi = 0
        vincite_ambata = 0
        vincite_ambo = 0
        vincite_terno = 0

        for est_idx, ruota_found, _ in occ_spia:
            est_spia = self.archivio[est_idx]
            subseq = self.archivio.get_subsequent_extractions(est_idx, colpi)
            colpi_effettivi = len(subseq)

            caso = CasoTecnicaDettaglio(
                id_concorso=est_spia.id_concorso,
                data_spia=est_spia.data,
                ruota_spia=ruota_found,
                ruote_gioco=r_gioco,
                numeri_in_gioco=lista_numeri_scelti_raw,
                esito=EsitoColpo(positivo=False),
                colpi_valutati=colpi_effettivi
            )

            # Raccoglie estrazioni per la visualizzazione nel quadro colorato
            vinto_questo_caso = False

            for c_idx, est_sub in enumerate(subseq, 1):
                for rg in r_gioco:
                    nums_usciti = list(est_sub.get_numeri(rg))
                    caso.estrazioni_colpi.append((c_idx, est_sub.id_concorso, est_sub.data, rg, nums_usciti))

                    if not vinto_questo_caso:
                        presi = set_numeri_scelti.intersection(set(nums_usciti))
                        if len(presi) >= 1:
                            vinto_questo_caso = True
                            somma_colpi += c_idx

                            tipo_s = "Ambata"
                            if len(presi) >= 3:
                                tipo_s = "Terno"
                                vincite_terno += 1
                                vincite_ambo += 1
                                vincite_ambata += 1
                            elif len(presi) >= 2:
                                tipo_s = "Ambo"
                                vincite_ambo += 1
                                vincite_ambata += 1
                            else:
                                vincite_ambata += 1

                            caso.esito = EsitoColpo(
                                positivo=True,
                                colpo=c_idx,
                                data_esito=est_sub.data,
                                ruota_esito=rg,
                                numeri_usciti=sorted(list(presi)),
                                tipo_sortita=tipo_s
                            )

            if vinto_questo_caso:
                casi_vinti += 1
            else:
                if colpi_effettivi < colpi:
                    caso.esito = EsitoColpo(positivo=False, tipo_sortita="In corso")
                    casi_in_corso += 1
                else:
                    caso.esito = EsitoColpo(positivo=False, tipo_sortita="Negativo")
                    casi_persi += 1

            casi_dettagliati.append(caso)

        casi_valutati_tot = casi_vinti + casi_persi
        pct_win = (casi_vinti / casi_valutati_tot * 100.0) if casi_valutati_tot > 0 else 0.0
        colpo_medio = (somma_colpi / casi_vinti) if casi_vinti > 0 else 0.0

        return RisultatoTecnicaSpieIA(
            numero_spia=numero_spia,
            ruota_spia=r_spia,
            ruote_gioco=r_gioco,
            data_inizio=d_min,
            data_fine=d_max,
            colpi_gioco=colpi,
            k_numeri=k_val,
            numeri_consigliati=numeri_scelti_top,
            totale_casi=len(occ_spia),
            casi_positivi=casi_vinti,
            casi_negativi=casi_persi,
            casi_in_corso=casi_in_corso,
            percentuale_successo=round(pct_win, 2),
            colpo_medio=round(colpo_medio, 2),
            vincite_ambata=vincite_ambata,
            vincite_ambo=vincite_ambo,
            vincite_terno=vincite_terno,
            casi=casi_dettagliati
        )

    def elabora_tecnica_multi_periodo(
        self,
        numero_spia: int,
        ruota_spia: str,
        ruote_gioco: Optional[List[str]] = None,
        periodi: Optional[List[Tuple[date, date]]] = None,
        colpi: int = 9,
        k_numeri: int = 5,
        peso_frequenza: float = 0.40,
        peso_ciclometria: float = 0.35,
        peso_ia: float = 0.25
    ) -> Dict:
        """
        Esegue l'analisi tecnica su più periodi temporali distinti, confrontandone i risultati.
        Restituisce un dict con:
          - 'periodi': lista di (etichetta, RisultatoTecnicaSpieIA) per ciascun sotto-periodo
          - 'globale': RisultatoTecnicaSpieIA sull'unione di tutti i periodi (d_min..d_max globale)
          - 'confronto': statistiche per confronto cross-periodo
        """
        if not periodi:
            # Fallback: periodo unico = tutto l'archivio
            d_ini = self.archivio[0].data if len(self.archivio) > 0 else date(2016, 1, 1)
            d_fin = self.archivio[-1].data if len(self.archivio) > 0 else date.today()
            periodi = [(d_ini, d_fin)]

        risultati_per_periodo: List[Tuple[str, RisultatoTecnicaSpieIA]] = []
        d_globale_min = periodi[0][0]
        d_globale_max = periodi[-1][1]

        for i, (d_ini, d_fin) in enumerate(periodi):
            etichetta = f"Periodo {i+1} ({d_ini.strftime('%d/%m/%Y')} – {d_fin.strftime('%d/%m/%Y')})"
            try:
                res_periodo = self.elabora_tecnica(
                    numero_spia=numero_spia,
                    ruota_spia=ruota_spia,
                    ruote_gioco=ruote_gioco,
                    data_inizio=d_ini,
                    data_fine=d_fin,
                    colpi=colpi,
                    k_numeri=k_numeri,
                    peso_frequenza=peso_frequenza,
                    peso_ciclometria=peso_ciclometria,
                    peso_ia=peso_ia
                )
            except Exception:
                continue
            risultati_per_periodo.append((etichetta, res_periodo))
            # Aggiorna range globale
            d_globale_min = min(d_globale_min, d_ini)
            d_globale_max = max(d_globale_max, d_fin)

        # Calcolo periodo globale (unione date)
        risultato_globale = self.elabora_tecnica(
            numero_spia=numero_spia,
            ruota_spia=ruota_spia,
            ruote_gioco=ruote_gioco,
            data_inizio=d_globale_min,
            data_fine=d_globale_max,
            colpi=colpi,
            k_numeri=k_numeri,
            peso_frequenza=peso_frequenza,
            peso_ciclometria=peso_ciclometria,
            peso_ia=peso_ia
        )

        # Tabella di confronto cross-periodo per ogni numero consigliato (globale)
        confronto_numeri: List[Dict] = []
        for nd in risultato_globale.numeri_consigliati:
            riga = {
                "numero": nd.numero,
                "score_globale": nd.score_totale,
                "presenze_per_periodo": []
            }
            for etichetta, rp in risultati_per_periodo:
                trovato = next((x for x in rp.numeri_consigliati if x.numero == nd.numero), None)
                riga["presenze_per_periodo"].append({
                    "periodo": etichetta,
                    "presenze": trovato.presenze if trovato else 0,
                    "score": trovato.score_totale if trovato else 0.0,
                    "in_top": trovato is not None
                })
            confronto_numeri.append(riga)

        return {
            "periodi": risultati_per_periodo,
            "globale": risultato_globale,
            "confronto": confronto_numeri,
        }

    def elabora_tecnica_due_tempi(
        self,
        numero_spia: int,
        ruota_spia: str,
        ruote_gioco: Optional[List[str]] = None,
        periodo_studio: Optional[Tuple[date, date]] = None,
        periodo_verifica: Optional[Tuple[date, date]] = None,
        colpi: int = 9,
        k_numeri: int = 5,
        peso_frequenza: float = 0.40,
        peso_ciclometria: float = 0.35,
        peso_ia: float = 0.25
    ) -> RisultatoVerifica2Tempi:
        """
        Esegue la Tecnica su Spie a 2 Tempi per la Verifica dell'Attendibilità Reale:
        - TEMPO 1 (Studio): ricerca e calcolo dei 5..10 numeri consigliati nel periodo storico.
        - TEMPO 2 (Verifica Attendibilità): test out-of-sample di quei numeri sul periodo successivo.
        """
        tot_est = len(self.archivio)
        if tot_est == 0:
            raise ValueError("Archivio vuoto.")

        # Default Tempo 1: es. 2015 - 2024 (o prima metà archivio se non disponibile)
        if not periodo_studio:
            d_ini_t1 = self.archivio[0].data
            d_fin_t1 = self.archivio[max(0, int(tot_est * 0.75))].data
            periodo_studio = (d_ini_t1, d_fin_t1)

        # Default Tempo 2: es. 2025 - oggi (o ultima parte archivio)
        if not periodo_verifica:
            d_ini_t2 = periodo_studio[1]
            d_fin_t2 = self.archivio[-1].data
            periodo_verifica = (d_ini_t2, d_fin_t2)

        r_spia = normalize_ruota(ruota_spia) or "BA"
        r_gioco = [normalize_ruota(r) for r in (ruote_gioco or [r_spia]) if normalize_ruota(r)]
        k_val = max(5, min(10, k_numeri))

        # ── 1. Elaborazione Studio Tempo 1 ────────────────────────────────────
        res_t1 = self.elabora_tecnica(
            numero_spia=numero_spia,
            ruota_spia=r_spia,
            ruote_gioco=r_gioco,
            data_inizio=periodo_studio[0],
            data_fine=periodo_studio[1],
            colpi=colpi,
            k_numeri=k_val,
            peso_frequenza=peso_frequenza,
            peso_ciclometria=peso_ciclometria,
            peso_ia=peso_ia
        )

        # Numeri ricavati da testare nel Tempo 2
        set_numeri_scelti = {x.numero for x in res_t1.numeri_consigliati}
        lista_numeri_scelti_raw = [x.numero for x in res_t1.numeri_consigliati]

        # ── 2. Verifica Attendibilità nel Tempo 2 ─────────────────────────────
        d_min_t2, d_max_t2 = periodo_verifica
        start_idx_t2 = 0
        end_idx_t2 = tot_est - 1

        for i, est in enumerate(self.archivio.estrazioni):
            if est.data >= d_min_t2:
                start_idx_t2 = i
                break
        for i in range(tot_est - 1, -1, -1):
            if self.archivio[i].data <= d_max_t2:
                end_idx_t2 = i
                break

        # Occorrenze della spia nel Tempo 2
        occ_spia_t2 = self.archivio.find_occurrences(
            num=numero_spia,
            ruote=[r_spia],
            start_idx=start_idx_t2,
            end_idx=end_idx_t2
        )

        casi_t2: List[CasoTecnicaDettaglio] = []
        casi_vinti_t2 = 0
        casi_persi_t2 = 0
        casi_in_corso_t2 = 0
        somma_colpi_t2 = 0
        vincite_ambata_t2 = 0
        vincite_ambo_t2 = 0
        vincite_terno_t2 = 0

        for est_idx, ruota_found, _ in occ_spia_t2:
            est_spia = self.archivio[est_idx]
            subseq = self.archivio.get_subsequent_extractions(est_idx, colpi)
            colpi_effettivi = len(subseq)

            caso = CasoTecnicaDettaglio(
                id_concorso=est_spia.id_concorso,
                data_spia=est_spia.data,
                ruota_spia=ruota_found,
                ruote_gioco=r_gioco,
                numeri_in_gioco=lista_numeri_scelti_raw,
                esito=EsitoColpo(positivo=False),
                colpi_valutati=colpi_effettivi
            )

            vinto_questo_caso = False

            for c_idx, est_sub in enumerate(subseq, 1):
                for rg in r_gioco:
                    nums_usciti = list(est_sub.get_numeri(rg))
                    caso.estrazioni_colpi.append((c_idx, est_sub.id_concorso, est_sub.data, rg, nums_usciti))

                    if not vinto_questo_caso:
                        presi = set_numeri_scelti.intersection(set(nums_usciti))
                        if len(presi) >= 1:
                            vinto_questo_caso = True
                            somma_colpi_t2 += c_idx

                            tipo_s = "Ambata"
                            if len(presi) >= 3:
                                tipo_s = "Terno"
                                vincite_terno_t2 += 1
                                vincite_ambo_t2 += 1
                                vincite_ambata_t2 += 1
                            elif len(presi) >= 2:
                                tipo_s = "Ambo"
                                vincite_ambo_t2 += 1
                                vincite_ambata_t2 += 1
                            else:
                                vincite_ambata_t2 += 1

                            caso.esito = EsitoColpo(
                                positivo=True,
                                colpo=c_idx,
                                data_esito=est_sub.data,
                                ruota_esito=rg,
                                numeri_usciti=sorted(list(presi)),
                                tipo_sortita=tipo_s
                            )

            if vinto_questo_caso:
                casi_vinti_t2 += 1
            else:
                if colpi_effettivi < colpi:
                    caso.esito = EsitoColpo(positivo=False, tipo_sortita="In corso")
                    casi_in_corso_t2 += 1
                else:
                    caso.esito = EsitoColpo(positivo=False, tipo_sortita="Negativo")
                    casi_persi_t2 += 1

            casi_t2.append(caso)

        casi_valutati_t2 = casi_vinti_t2 + casi_persi_t2
        pct_win_t2 = (casi_vinti_t2 / casi_valutati_t2 * 100.0) if casi_valutati_t2 > 0 else 0.0
        colpo_medio_t2 = (somma_colpi_t2 / casi_vinti_t2) if casi_vinti_t2 > 0 else 0.0

        # Determinazione del giudizio di attendibilità
        if len(occ_spia_t2) == 0:
            giudizio = "Nessun caso della spia rilevato nel Tempo 2 (Periodo di verifica)"
        elif pct_win_t2 >= 70.0:
            giudizio = f"🟢 ECCELLENTE ({pct_win_t2:.1f}% di successo nel Tempo 2 fuori campione)"
        elif pct_win_t2 >= 55.0:
            giudizio = f"🟡 BUONA / CONVALIDATA ({pct_win_t2:.1f}% di successo nel Tempo 2)"
        elif pct_win_t2 >= 40.0:
            giudizio = f"🟠 MODERATA ({pct_win_t2:.1f}% di successo nel Tempo 2)"
        else:
            giudizio = f"🔴 BASSA / NON CONVALIDATA ({pct_win_t2:.1f}% di successo nel Tempo 2)"

        return RisultatoVerifica2Tempi(
            risultato_studio_t1=res_t1,
            periodo_studio=periodo_studio,
            periodo_verifica=periodo_verifica,
            totale_casi_t2=len(occ_spia_t2),
            casi_positivi_t2=casi_vinti_t2,
            casi_negativi_t2=casi_persi_t2,
            casi_in_corso_t2=casi_in_corso_t2,
            percentuale_attendibilita_t2=round(pct_win_t2, 2),
            colpo_medio_t2=round(colpo_medio_t2, 2),
            vincite_ambata_t2=vincite_ambata_t2,
            vincite_ambo_t2=vincite_ambo_t2,
            vincite_terno_t2=vincite_terno_t2,
            casi_t2=casi_t2,
            giudizio_attendibilita=giudizio
        )
