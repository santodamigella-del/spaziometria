"""
engines/script_engine.py
Motore di Scripting & Tecniche Lotto ('SpazioScript Linux'),
ispirato all'ambiente Script di Spaziometria (LuigiB) con API Python dedicate,
regole complete del gioco del Lotto, gestione giocate, poste e resoconti di verifica.
"""

import math
import traceback
from dataclasses import dataclass, field
from datetime import date
from itertools import combinations
from typing import List, Dict, Optional, Tuple, Any, Union
from core.models import ArchivioLotto, Estrazione, EsitoColpo, RUOTE_STANDARD, RUOTE_NOMI, normalize_ruota
from core.math_utils import (
    fuori90, distanza_ciclometrica, figura, cadenza, decina,
    vertibile, diametrale, diametrale_in_decina, complemento_90, complemento_91
)


# Moltiplicatori lordi ufficiali del Lotto italiano (per 1 euro giocato su 1 ruota)
MOLTIPLICATORI_LOTTO = {
    1: 11.23,       # Estratto semplice
    2: 250.0,       # Ambo
    3: 4500.0,      # Terno
    4: 120000.0,    # Quaterna
    5: 6000000.0,   # Cinquina
}


@dataclass
class CasoGiocataScript:
    """Rappresenta una singola giocata/previsione lanciata dallo script e verificata storicamente."""
    numero_caso: int
    indice_estrazione: int
    id_concorso: int
    data_previsione: date
    numeri: List[int]
    ruote: List[str]
    colpi_previsti: int
    esito: EsitoColpo
    spesa_totale: float = 0.0
    vincita_lorda: float = 0.0
    dettaglio_vincite: str = ""
    estratto_preso: int = 0
    ambi_presi: int = 0
    terni_presi: int = 0
    quaterne_prese: int = 0


@dataclass
class RisultatoScriptTecnica:
    """Resoconto completo dell'esecuzione di uno script / tecnica Lotto."""
    successo: bool
    errore_msg: str = ""
    log_output: List[str] = field(default_factory=list)
    casi: List[CasoGiocataScript] = field(default_factory=list)
    totale_casi: int = 0
    casi_positivi: int = 0
    casi_negativi: int = 0
    casi_in_corso: int = 0
    percentuale_esito: float = 0.0
    colpo_medio: float = 0.0
    totale_estratti: int = 0
    totale_ambi: int = 0
    totale_terni: int = 0
    totale_quaterne: int = 0
    spesa_complessiva: float = 0.0
    vincita_complessiva: float = 0.0
    utile_netto: float = 0.0
    roi_percentuale: float = 0.0
    ultima_previsione: Optional[CasoGiocataScript] = None


# ── Libreria di Tecniche / Script Precaricati ─────────────────────────────────
SCRIPT_PREDEFINITI: Dict[str, str] = {
    "1. Tecnica Sommativa Classica (1° BA + 45)": '''# Tecnica Sommativa Classica (stile SpazioScript)
# Quando si presenta un'estrazione valida, calcola:
# Ambata = Fuori90(1° Estratto di Bari + 45)
# Abbinamenti = Vertibile e Diametrale dell'ambata
# Gioca per Estratto e Ambo su Bari e Cagliari

tot = EstrazioniArchivio()
Scrivi(f"Analisi Tecnica Sommativa su {tot} estrazioni...")

for i in range(IndiceInizio, IndiceFine + 1):
    # Esegue la tecnica ogni 9 estrazioni (ciclo di gioco) o su condizione specifica
    n1 = Estratto(i, "BA", 1)
    if n1 > 0 and i % 9 == 0:
        ambata = Fuori90(n1 + 45)
        abbin1 = Vertibile(ambata)
        abbin2 = Diametrale(ambata)
        numeri = sorted(list({ambata, abbin1, abbin2}))

        ImpostaGiocata(1, numeri, ["BA", "CA"], colpi=ColpiDefault)
        Gioca(i)
''',
    "2. Tecnica Spia 90 & Diametrali": '''# Tecnica Spia 90 (Ciclometria & Diametrali)
# Ogni volta che esce il numero 90 su una delle ruote scelte,
# mette in gioco il Diametrale (45), il suo Vertibile (54) e i numeri +/- 1

for i in range(IndiceInizio, IndiceFine + 1):
    for r in RuoteDefault:
        pos = Posizione(i, r, 90)
        if pos > 0:
            # Trovato 90 sulla ruota r in posizione pos
            n_base = Estratto(i, r, 1)
            diam = Diametrale(n_base)
            prev = sorted(list({45, 54, diam, Fuori90(diam + 1)}))
            Scrivi(f"Spia 90 rilevata su {r} al conc. {NumeroConcorso(i)} ({DataEstrazione(i)}) -> Gioco {prev}")
            ImpostaGiocata(1, prev, [r], colpi=ColpiDefault)
            Gioca(i)
''',
    "3. Tecnica Isotopia & Distanza 45 (Ambo Diametrale)": '''# Ricerca Ambi Diametrali (distanza 45) estratti sulla stessa ruota
# Quando su una ruota escono due numeri a distanza 45,
# ricava la previsione con i loro vertibili e la somma fuori 90

for i in range(IndiceInizio, IndiceFine + 1):
    for r in RuoteDefault:
        estratti = [Estratto(i, r, p) for p in range(1, 6)]
        trovato = False
        for a_idx in range(5):
            for b_idx in range(a_idx + 1, 5):
                a, b = estratti[a_idx], estratti[b_idx]
                if Distanza(a, b) == 45:
                    s = Fuori90(a + b)
                    prev = sorted(list({s, Vertibile(a), Vertibile(b)}))
                    ImpostaGiocata(1, prev, [r], colpi=ColpiDefault)
                    Gioca(i)
                    trovato = True
                    break
            if trovato:
                break
''',
    "4. Tecnica Terzina Simmetrica & Ritardo": '''# Tecnica su Numeri in Terzina Simmetrica (distanza 30)
# Cerca un numero con ritardo >= 30 e gioca la sua terzina simmetrica

for i in range(IndiceInizio, IndiceFine + 1):
    if i % 10 != 0:
        continue
    r = RuoteDefault[0]
    for p in range(1, 6):
        n = Estratto(i, r, p)
        if RitardoEstratto(n, r, i) >= 25:
            t1 = n
            t2 = Fuori90(n + 30)
            t3 = Fuori90(n + 60)
            ImpostaGiocata(1, [t1, t2, t3], [r], colpi=ColpiDefault)
            Gioca(i)
            break
''',
    "5. Template Tecnica Vuota": '''# Scrivi qui la tua Tecnica Lotto personalizzata!
# Variabili già pronte: IndiceInizio, IndiceFine, RuoteDefault, ColpiDefault
# Funzioni principali:
#   Estratto(i, "BA", 1..5), Posizione(i, "BA", num), Fuori90(n), Distanza(a, b)
#   Vertibile(n), Diametrale(n), Figura(n), Cadenza(n), RitardoEstratto(n, "BA", i)
#   ImpostaGiocata(1, [numeri], ["BA"], colpi=ColpiDefault)
#   Gioca(i)
#   Scrivi("messaggio")

Scrivi("Inizio tecnica personalizzata...")
for i in range(IndiceInizio, IndiceFine + 1):
    # Esempio: gioca il 1° di Bari + 10 per 9 colpi
    if i == IndiceFine:
        n = Fuori90(Estratto(i, "BA", 1) + 10)
        ImpostaGiocata(1, [n, Vertibile(n)], ["BA"], colpi=ColpiDefault)
        Gioca(i)
'''
}


class _SpazioScriptContext:
    """Contesto di esecuzione isolato con tutte le API del Lotto e gestione giocate."""

    def __init__(
        self,
        archivio: ArchivioLotto,
        idx_start: int,
        idx_end: int,
        ruote_default: List[str],
        colpi_default: int,
        interrompi_primo_esito: bool,
        poste: Dict[int, float]
    ):
        self.archivio = archivio
        self.idx_start = idx_start
        self.idx_end = idx_end
        self.ruote_default = ruote_default
        self.colpi_default = colpi_default
        self.interrompi_primo_esito = interrompi_primo_esito
        self.poste = poste  # {1: euro_estratto, 2: euro_ambo, 3: euro_terno, 4: euro_quaterna}

        self.logs: List[str] = []
        self.casi: List[CasoGiocataScript] = []
        self._giocate_impostate: Dict[int, Dict[str, Any]] = {}
        self._caso_counter = 0

    # ── API Archivio ──────────────────────────────────────────────────────────
    def estrazioni_archivio(self) -> int:
        return len(self.archivio)

    def data_estrazione(self, idx: int) -> str:
        est = self.archivio.get_by_index(idx)
        return est.data.strftime("%d/%m/%Y") if est else ""

    def numero_concorso(self, idx: int) -> int:
        est = self.archivio.get_by_index(idx)
        return est.id_concorso if est else 0

    def _norm_ruota(self, r: Union[str, int]) -> str:
        if isinstance(r, int):
            if 1 <= r <= len(RUOTE_STANDARD):
                return RUOTE_STANDARD[r - 1]
            return "BA"
        return normalize_ruota(str(r)) or "BA"

    def estratto(self, idx: int, ruota: Union[str, int], pos: int) -> int:
        est = self.archivio.get_by_index(idx)
        if not est or not (1 <= pos <= 5):
            return 0
        r_norm = self._norm_ruota(ruota)
        nums = est.get_numeri(r_norm)
        return nums[pos - 1] if len(nums) >= pos else 0

    def posizione(self, idx: int, ruota: Union[str, int], numero: int) -> int:
        est = self.archivio.get_by_index(idx)
        if not est:
            return 0
        r_norm = self._norm_ruota(ruota)
        nums = est.get_numeri(r_norm)
        try:
            return nums.index(numero) + 1
        except ValueError:
            return 0

    def verifica_numero(self, idx: int, ruota: Union[str, int], numero: int) -> bool:
        return self.posizione(idx, ruota, numero) > 0

    def ritardo_estratto(self, numero: int, ruota: Union[str, int], idx_rif: int) -> int:
        r_norm = self._norm_ruota(ruota)
        rit = 0
        for i in range(min(idx_rif, len(self.archivio) - 1), -1, -1):
            if numero in self.archivio[i].get_numeri(r_norm):
                return rit
            rit += 1
        return rit

    def frequenza_estratto(self, numero: int, ruota: Union[str, int], idx_ini: int, idx_fin: int) -> int:
        r_norm = self._norm_ruota(ruota)
        occ = self.archivio.find_occurrences(numero, ruotes_filter := [r_norm], start_idx=max(0, idx_ini), end_idx=min(len(self.archivio) - 1, idx_fin))
        return len(occ)

    # ── API Output & Gioco ────────────────────────────────────────────────────
    def scrivi(self, testo: Any):
        self.logs.append(str(testo))

    def imposta_giocata(
        self,
        num_giocata: int,
        numeri: List[int],
        ruote: List[Union[str, int]],
        poste: Optional[Dict[int, float]] = None,
        colpi: Optional[int] = None
    ):
        nums_puliti = sorted(list({fuori90(int(n)) for n in numeri if int(n) > 0}))
        if not nums_puliti:
            return
        ruote_pulite = []
        for r in ruote:
            if str(r).upper() in ("TT", "TUTTE", "ALL"):
                ruote_pulite = list(RUOTE_STANDARD)
                break
            rn = self._norm_ruota(r)
            if rn not in ruote_pulite:
                ruote_pulite.append(rn)
        if not ruote_pulite:
            ruote_pulite = list(self.ruote_default)

        self._giocate_impostate[num_giocata] = {
            "numeri": nums_puliti,
            "ruote": ruote_pulite,
            "poste": poste if poste is not None else dict(self.poste),
            "colpi": colpi if colpi is not None else self.colpi_default
        }

    def gioca(self, idx_partenza: int):
        if not self._giocate_impostate:
            return

        est_start = self.archivio.get_by_index(idx_partenza)
        if not est_start:
            return

        for g_id, g_data in self._giocate_impostate.items():
            self._caso_counter += 1
            numeri = g_data["numeri"]
            ruote = g_data["ruote"]
            poste = g_data["poste"]
            colpi = g_data["colpi"]

            set_num = set(numeri)
            subseq = self.archivio.get_subsequent_extractions(idx_partenza, colpi)
            colpi_eff = len(subseq)

            # Calcola numero di combinazioni per sorte (per calcolo economico realistico)
            q = len(numeri)
            n_ruote = len(ruote)
            comb_estr = q
            comb_ambi = math.comb(q, 2) if q >= 2 else 0
            comb_terni = math.comb(q, 3) if q >= 3 else 0
            comb_quat = math.comb(q, 4) if q >= 4 else 0

            spesa_per_colpo = (
                poste.get(1, 0.0) +
                (poste.get(2, 0.0) if comb_ambi > 0 else 0.0) +
                (poste.get(3, 0.0) if comb_terni > 0 else 0.0) +
                (poste.get(4, 0.0) if comb_quat > 0 else 0.0)
            ) * n_ruote

            spesa_totale = 0.0
            vincita_lorda = 0.0
            esito_finale = EsitoColpo(positivo=False, tipo_sortita="In corso" if colpi_eff < colpi else "Negativo")

            c_estr = 0
            c_ambi = 0
            c_terni = 0
            c_quat = 0
            dettagli_v = []

            for c_idx, est_sub in enumerate(subseq, 1):
                spesa_totale += spesa_per_colpo
                vinto_in_questo_colpo = False

                for r in ruote:
                    usciti = set(est_sub.get_numeri(r))
                    presi = sorted(list(set_num.intersection(usciti)))
                    k = len(presi)
                    if k >= 1:
                        vinto_in_questo_colpo = True
                        # Calcolo premi
                        if poste.get(1, 0.0) > 0 and comb_estr > 0:
                            c_estr += k
                            vincita_lorda += (poste[1] * MOLTIPLICATORI_LOTTO[1] / comb_estr) * k
                        if k >= 2 and poste.get(2, 0.0) > 0 and comb_ambi > 0:
                            n_a = math.comb(k, 2)
                            c_ambi += n_a
                            vincita_lorda += (poste[2] * MOLTIPLICATORI_LOTTO[2] / comb_ambi) * n_a
                        if k >= 3 and poste.get(3, 0.0) > 0 and comb_terni > 0:
                            n_t = math.comb(k, 3)
                            c_terni += n_t
                            vincita_lorda += (poste[3] * MOLTIPLICATORI_LOTTO[3] / comb_terni) * n_t
                        if k >= 4 and poste.get(4, 0.0) > 0 and comb_quat > 0:
                            n_q = math.comb(k, 4)
                            c_quat += n_q
                            vincita_lorda += (poste[4] * MOLTIPLICATORI_LOTTO[4] / comb_quat) * n_q

                        tipo_s = "Estratto" if k == 1 else ("Ambo" if k == 2 else ("Terno" if k == 3 else "Quaterna"))
                        dettagli_v.append(f"{tipo_s} {presi} su {r} al {c_idx}°c")

                        if not esito_finale.positivo:
                            esito_finale = EsitoColpo(
                                positivo=True,
                                colpo=c_idx,
                                data_esito=est_sub.data,
                                ruota_esito=r,
                                numeri_usciti=presi,
                                tipo_sortita=tipo_s
                            )

                if vinto_in_questo_colpo and self.interrompi_primo_esito:
                    break

            caso = CasoGiocataScript(
                numero_caso=self._caso_counter,
                indice_estrazione=idx_partenza,
                id_concorso=est_start.id_concorso,
                data_previsione=est_start.data,
                numeri=numeri,
                ruote=ruote,
                colpi_previsti=colpi,
                esito=esito_finale,
                spesa_totale=round(spesa_totale, 2),
                vincita_lorda=round(vincita_lorda, 2),
                dettaglio_vincite=" | ".join(dettagli_v) if dettagli_v else "-",
                estratto_preso=c_estr,
                ambi_presi=c_ambi,
                terni_presi=c_terni,
                quaterne_prese=c_quat
            )
            self.casi.append(caso)

        # Reset giocate impostate per il prossimo ciclo
        self._giocate_impostate.clear()


class ScriptEngine:
    """Motore di esecuzione controllata per Tecniche & Script Lotto."""

    def __init__(self, archivio: ArchivioLotto):
        self.archivio = archivio

    def esegui_script(
        self,
        codice_script: str,
        data_inizio: Optional[date] = None,
        data_fine: Optional[date] = None,
        ruote_default: Optional[List[str]] = None,
        colpi_default: int = 9,
        interrompi_primo_esito: bool = True,
        poste: Optional[Dict[int, float]] = None
    ) -> RisultatoScriptTecnica:
        """Esegue lo script utente sull'archivio storico e restituisce il resoconto completo."""
        tot_est = len(self.archivio)
        if tot_est == 0:
            return RisultatoScriptTecnica(successo=False, errore_msg="Archivio estrazioni vuoto.")

        d_min = data_inizio if data_inizio else self.archivio[0].data
        d_max = data_fine if data_fine else self.archivio[-1].data

        idx_start = 0
        idx_end = tot_est - 1
        for i, est in enumerate(self.archivio.estrazioni):
            if est.data >= d_min:
                idx_start = i
                break
        for i in range(tot_est - 1, -1, -1):
            if self.archivio[i].data <= d_max:
                idx_end = i
                break

        if idx_end < idx_start:
            idx_start = 0
            idx_end = tot_est - 1

        r_def = [normalize_ruota(r) for r in (ruote_default or ["BA"]) if normalize_ruota(r)]
        if not r_def:
            r_def = ["BA"]

        poste_eff = poste if poste is not None else {1: 1.0, 2: 1.0, 3: 0.0, 4: 0.0}

        ctx = _SpazioScriptContext(
            archivio=self.archivio,
            idx_start=idx_start,
            idx_end=idx_end,
            ruote_default=r_def,
            colpi_default=max(1, min(24, colpi_default)),
            interrompi_primo_esito=interrompi_primo_esito,
            poste=poste_eff
        )

        # Costruisci namespace sicuro con tutte le API Lotto
        env: Dict[str, Any] = {
            "__builtins__": {
                "range": range, "len": len, "int": int, "float": float, "str": str,
                "bool": bool, "list": list, "dict": dict, "set": set, "tuple": tuple,
                "sorted": sorted, "min": min, "max": max, "sum": sum, "abs": abs,
                "enumerate": enumerate, "zip": zip, "round": round, "all": all, "any": any,
                "print": ctx.scrivi
            },
            "math": math,
            # Variabili di contesto della tecnica
            "IndiceInizio": idx_start,
            "IndiceFine": idx_end,
            "RuoteDefault": r_def,
            "ColpiDefault": colpi_default,
            "RUOTE_STANDARD": list(RUOTE_STANDARD),
            # Funzioni Archivio & SpazioScript
            "EstrazioniArchivio": ctx.estrazioni_archivio,
            "DataEstrazione": ctx.data_estrazione,
            "NumeroConcorso": ctx.numero_concorso,
            "Estratto": ctx.estratto,
            "Posizione": ctx.posizione,
            "VerificaNumero": ctx.verifica_numero,
            "RitardoEstratto": ctx.ritardo_estratto,
            "FrequenzaEstratto": ctx.frequenza_estratto,
            "Scrivi": ctx.scrivi,
            "ImpostaGiocata": ctx.imposta_giocata,
            "Gioca": ctx.gioca,
            # Funzioni Matematiche del 90
            "Fuori90": fuori90,
            "Distanza": distanza_ciclometrica,
            "Figura": figura,
            "Cadenza": cadenza,
            "Decina": decina,
            "Vertibile": vertibile,
            "Diametrale": diametrale,
            "DiametraleD": diametrale_in_decina,
            "Compl90": complemento_90,
            "Compl91": complemento_91,
        }

        try:
            exec(codice_script, env, env)
        except Exception as exc:
            tb = traceback.format_exc(limit=3)
            return RisultatoScriptTecnica(
                successo=False,
                errore_msg=f"Errore nello script: {type(exc).__name__}: {exc}\n{tb}",
                log_output=ctx.logs
            )

        # Calcolo metriche finali del resoconto
        casi = ctx.casi
        tot_casi = len(casi)
        vinti = sum(1 for c in casi if c.esito.positivo)
        persi = sum(1 for c in casi if not c.esito.positivo and c.esito.tipo_sortita == "Negativo")
        in_corso = sum(1 for c in casi if c.esito.tipo_sortita == "In corso")

        valutati = vinti + persi
        pct_esito = (vinti / valutati * 100.0) if valutati > 0 else 0.0
        colpo_medio = (sum(c.esito.colpo for c in casi if c.esito.positivo and c.esito.colpo) / vinti) if vinti > 0 else 0.0

        tot_estr = sum(c.estratto_preso for c in casi)
        tot_ambi = sum(c.ambi_presi for c in casi)
        tot_terni = sum(c.terni_presi for c in casi)
        tot_quat = sum(c.quaterne_prese for c in casi)

        spesa_tot = sum(c.spesa_totale for c in casi)
        vincita_tot = sum(c.vincita_lorda for c in casi)
        utile = vincita_tot - spesa_tot
        roi = (utile / spesa_tot * 100.0) if spesa_tot > 0 else 0.0

        return RisultatoScriptTecnica(
            successo=True,
            log_output=ctx.logs,
            casi=casi,
            totale_casi=tot_casi,
            casi_positivi=vinti,
            casi_negativi=persi,
            casi_in_corso=in_corso,
            percentuale_esito=round(pct_esito, 2),
            colpo_medio=round(colpo_medio, 2),
            totale_estratti=tot_estr,
            totale_ambi=tot_ambi,
            totale_terni=tot_terni,
            totale_quaterne=tot_quat,
            spesa_complessiva=round(spesa_tot, 2),
            vincita_complessiva=round(vincita_tot, 2),
            utile_netto=round(utile, 2),
            roi_percentuale=round(roi, 2),
            ultima_previsione=casi[-1] if casi else None
        )
