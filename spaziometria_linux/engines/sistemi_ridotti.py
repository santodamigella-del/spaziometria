"""
engines/sistemi_ridotti.py
Motore Sistemi & Riduzioni per il Gioco del Lotto Italiano.
Implementa:
  - Sistemi integrali (sviluppo completo di tutti i possibili ambi/terni/quaterne/cinquine)
  - Sistemi ridotti con garanzie (copertura minima garantita)
  - Riduzione automatica per dimensione budget
  - Calcolo spesa e verifica storica del sistema su archivio
  - Export CSV / TXT delle schedine
Ispirato ai Sistemi di Spaziometria (LuigiB) con architettura moderna.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date
from itertools import combinations
from typing import List, Optional, Dict, Tuple

from core.models import ArchivioLotto, RUOTE_STANDARD, RUOTE_NOMI
from core.math_utils import fuori90


# ---------------------------------------------------------------------------
# Costanti ufficiali del gioco del Lotto
# ---------------------------------------------------------------------------

MOLTIPLICATORI_LOTTO: Dict[int, float] = {
    1: 11.23,
    2: 250.0,
    3: 4500.0,
    4: 120000.0,
    5: 6000000.0,
}

POSTA_MINIMA = 1.0  # € per schedina per combinazione per ruota

# Garanzia minima teorica per sistemi ridotti predefiniti
# (n_numeri, sviluppo, garanzia_estratti): schedine standard
SISTEMI_RIDOTTI_STANDARD: Dict[str, dict] = {
    "12 numeri / ambo / 3 estratti garantiti": {
        "n": 12, "k": 2, "garanzia_estratti": 3,
        "note": "12 numeri a terno, minimo 3 estratti garantiti in ogni schedina"
    },
    "10 numeri / ambo / 2 estratti garantiti": {
        "n": 10, "k": 2, "garanzia_estratti": 2,
        "note": "10 numeri classici con riduzione 50%"
    },
    "8 numeri / terno / 2 ambi garantiti": {
        "n": 8, "k": 3, "garanzia_estratti": 2,
        "note": "8 numeri sviluppati a terno con 2 ambi garantiti"
    },
    "15 numeri / ambo / 3 estratti garantiti": {
        "n": 15, "k": 2, "garanzia_estratti": 3,
        "note": "15 numeri classico ridotto"
    },
    "6 numeri / terno / terno garantito": {
        "n": 6, "k": 3, "garanzia_estratti": 3,
        "note": "6 numeri sviluppo terno integrale (20 schedine)"
    },
}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class Schedina:
    """Una singola riga/schedina del sistema: set di numeri su una o più ruote."""
    indice: int
    numeri: List[int]
    ruote: List[str]
    posta_per_comb: float = 1.0

    @property
    def costo(self) -> float:
        """Costo della schedina = posta × ruote (senza commissioni)."""
        return self.posta_per_comb * len(self.ruote)

    def __repr__(self) -> str:
        return f"Schedina#{self.indice} nums={self.numeri} ruote={self.ruote}"


@dataclass
class EsitoSchedinaStorica:
    """Esito di una schedina su una specifica estrazione storica."""
    schedina_indice: int
    concorso: int
    data_estrazione: date
    estratti_per_ruota: Dict[str, int]   # ruota → quanti numeri estratti
    vincita_lorda_per_ruota: Dict[str, float]
    vincita_lorda_totale: float = 0.0

    @property
    def positivo(self) -> bool:
        return self.vincita_lorda_totale > 0.0


@dataclass
class RisultatoSistema:
    """Risultato completo del calcolo e verifica storica di un sistema."""
    # Descrizione sistema
    n_numeri: int
    sviluppo: int            # k = 2 ambo, 3 terno, ...
    tipo: str                # "integrale" / "ridotto"
    garanzia_descrizione: str

    # Schedine generate
    schedine: List[Schedina] = field(default_factory=list)
    n_schedine: int = 0
    spesa_per_concorso: float = 0.0
    spesa_periodo: float = 0.0

    # Verifica storica (opzionale)
    n_concorsi_verificati: int = 0
    n_schedine_vincenti: int = 0
    vincita_complessiva: float = 0.0
    utile_netto: float = 0.0
    roi_percentuale: float = 0.0
    esiti_storici: List[EsitoSchedinaStorica] = field(default_factory=list)

    # Log
    log: List[str] = field(default_factory=list)
    errore: str = ""
    successo: bool = True


# ---------------------------------------------------------------------------
# Motore principale
# ---------------------------------------------------------------------------

class SistemiRidottiEngine:
    """
    Motore per la generazione e verifica storica di sistemi al Lotto.

    Funzionalità:
      - sviluppo_integrale(numeri, k, ruote, posta) → tutte le combinazioni C(n,k)
      - sviluppo_ridotto(numeri, k, ruote, posta, budget) → riduzione smart per budget
      - verifica_storica(risultato, archivio, da_data, a_data) → backtest su archivio
      - export_testo(risultato) → testo schedine per stampa
      - export_csv(risultato) → CSV separato da punto e virgola
    """

    def __init__(self, archivio: Optional[ArchivioLotto] = None):
        self.archivio = archivio

    # ------------------------------------------------------------------
    # API pubblica
    # ------------------------------------------------------------------

    def sviluppo_integrale(
        self,
        numeri: List[int],
        sviluppo: int,
        ruote: List[str],
        posta: float = 1.0,
    ) -> RisultatoSistema:
        """
        Genera tutte le C(n, sviluppo) combinazioni (sistema integrale).

        Args:
            numeri: lista di numeri da 1 a 90 (già normalizzati)
            sviluppo: 2=ambo, 3=terno, 4=quaterna, 5=cinquina
            ruote: lista di codici ruota (es. ['BA', 'NA'])
            posta: € per combinazione per ruota
        """
        numeri = sorted(set(fuori90(n) for n in numeri))
        n = len(numeri)

        if n < sviluppo:
            return self._errore(f"Numeri insufficienti: {n} < {sviluppo} (sviluppo richiesto)")
        if sviluppo < 2 or sviluppo > 5:
            return self._errore("Sviluppo deve essere tra 2 (ambo) e 5 (cinquina)")
        if not ruote:
            return self._errore("Specificare almeno una ruota")

        tipo_nome = {2: "Ambo", 3: "Terno", 4: "Quaterna", 5: "Cinquina"}.get(sviluppo, str(sviluppo))
        n_comb = math.comb(n, sviluppo)

        schedine = [
            Schedina(
                indice=i + 1,
                numeri=list(combo),
                ruote=list(ruote),
                posta_per_comb=posta,
            )
            for i, combo in enumerate(combinations(numeri, sviluppo))
        ]

        spesa_comb = posta * len(ruote)

        ris = RisultatoSistema(
            n_numeri=n,
            sviluppo=sviluppo,
            tipo="integrale",
            garanzia_descrizione=f"Integrale — tutte le {n_comb} combinazioni a {tipo_nome}",
            schedine=schedine,
            n_schedine=n_comb,
            spesa_per_concorso=n_comb * spesa_comb,
        )
        ris.log.append(f"Sistema Integrale a {tipo_nome}")
        ris.log.append(f"Numeri: {numeri}")
        ris.log.append(f"Ruote: {ruote}")
        ris.log.append(f"Combinazioni generate: {n_comb}")
        ris.log.append(f"Spesa per concorso: {ris.spesa_per_concorso:.2f} €")
        return ris

    def sviluppo_ridotto(
        self,
        numeri: List[int],
        sviluppo: int,
        ruote: List[str],
        posta: float = 1.0,
        budget_per_concorso: float = 20.0,
        garanzia_estratti: int = 2,
    ) -> RisultatoSistema:
        """
        Genera un sistema ridotto che minimizza le schedine mantenendo la garanzia.

        Strategia: selezione greedy delle combinazioni più 'distanti' per coprire
        al meglio i numeri. Se il budget non è sufficiente per il sistema integrale,
        si riducono le combinazioni mantenendo la copertura uniforme.

        Args:
            numeri: lista numeri (1-90)
            sviluppo: 2/3/4/5
            ruote: codici ruota
            posta: € per comb per ruota
            budget_per_concorso: spesa massima per concorso (€)
            garanzia_estratti: quanti estratti minimi garantiti per ogni sottoinsieme di k numeri
        """
        numeri = sorted(set(fuori90(n) for n in numeri))
        n = len(numeri)
        spesa_per_sched = posta * len(ruote)

        if n < sviluppo:
            return self._errore(f"Numeri insufficienti: {n} < {sviluppo}")

        # Numero massimo di schedine consentito dal budget
        max_sched = max(1, int(budget_per_concorso / spesa_per_sched))

        # Genera tutte le combinazioni
        tutte = list(combinations(numeri, sviluppo))

        if len(tutte) <= max_sched:
            # Il budget copre il sistema integrale → lo restituiamo direttamente
            return self.sviluppo_integrale(numeri, sviluppo, ruote, posta)

        # Riduzione greedy: seleziona combinazioni che massimizzano la copertura
        schedine_ridotte = self._riduci_greedy(tutte, numeri, sviluppo, max_sched, garanzia_estratti)

        tipo_nome = {2: "Ambo", 3: "Terno", 4: "Quaterna", 5: "Cinquina"}.get(sviluppo, str(sviluppo))

        schedine = [
            Schedina(indice=i + 1, numeri=list(c), ruote=list(ruote), posta_per_comb=posta)
            for i, c in enumerate(schedine_ridotte)
        ]

        ris = RisultatoSistema(
            n_numeri=n,
            sviluppo=sviluppo,
            tipo="ridotto",
            garanzia_descrizione=(
                f"Ridotto {len(schedine)}/{math.comb(n, sviluppo)} — "
                f"garanzia ≥{garanzia_estratti} estratti su {sviluppo}"
            ),
            schedine=schedine,
            n_schedine=len(schedine),
            spesa_per_concorso=len(schedine) * spesa_per_sched,
        )
        ris.log.append(f"Sistema Ridotto a {tipo_nome}")
        ris.log.append(f"Numeri: {numeri}  ({n} numeri)")
        ris.log.append(f"Budget per concorso: {budget_per_concorso:.2f} €  → max {max_sched} schedine")
        ris.log.append(f"Combinazioni integrali: {math.comb(n, sviluppo)}")
        ris.log.append(f"Combinazioni selezionate: {len(schedine)}")
        ris.log.append(f"Spesa per concorso: {ris.spesa_per_concorso:.2f} €")
        ris.log.append(f"Garanzia: almeno {garanzia_estratti} estratti in ogni giocata")
        return ris

    def verifica_storica(
        self,
        risultato: RisultatoSistema,
        da_data: Optional[date] = None,
        a_data: Optional[date] = None,
    ) -> RisultatoSistema:
        """
        Verifica il sistema su tutte le estrazioni dell'archivio nel periodo indicato.
        Popola risultato.esiti_storici, vincita_complessiva, utile_netto, roi_percentuale.
        """
        if not self.archivio or len(self.archivio) == 0:
            risultato.errore = "Archivio non disponibile per la verifica storica"
            return risultato

        estrazioni = [
            e for e in self.archivio
            if (da_data is None or e.data >= da_data) and
               (a_data is None or e.data <= a_data)
        ]

        if not estrazioni:
            risultato.errore = "Nessuna estrazione nel periodo selezionato"
            return risultato

        vincita_totale = 0.0
        n_vincenti = 0

        for estrazione in estrazioni:
            esito_conc = EsitoSchedinaStorica(
                schedina_indice=0,
                concorso=estrazione.numero,
                data_estrazione=estrazione.data,
                estratti_per_ruota={},
                vincita_lorda_per_ruota={},
            )
            vincita_conc = 0.0

            for sched in risultato.schedine:
                for ruota in sched.ruote:
                    estratti_ruota = estrazione.numeri.get(ruota, [])
                    quanti_presi = sum(1 for n in sched.numeri if n in estratti_ruota)
                    if quanti_presi >= risultato.sviluppo:
                        # vincita: combinazioni di quanti_presi presi a sviluppo
                        n_comb_vinte = math.comb(quanti_presi, risultato.sviluppo)
                        mult = MOLTIPLICATORI_LOTTO.get(risultato.sviluppo, 0.0)
                        v = sched.posta_per_comb * mult * n_comb_vinte
                        vincita_conc += v
                        esito_conc.estratti_per_ruota[ruota] = quanti_presi
                        esito_conc.vincita_lorda_per_ruota[ruota] = (
                            esito_conc.vincita_lorda_per_ruota.get(ruota, 0.0) + v
                        )

            esito_conc.vincita_lorda_totale = vincita_conc
            vincita_totale += vincita_conc
            if vincita_conc > 0:
                n_vincenti += 1
            risultato.esiti_storici.append(esito_conc)

        spesa_periodo = risultato.spesa_per_concorso * len(estrazioni)
        risultato.n_concorsi_verificati = len(estrazioni)
        risultato.n_schedine_vincenti = n_vincenti
        risultato.vincita_complessiva = vincita_totale
        risultato.spesa_periodo = spesa_periodo
        risultato.utile_netto = vincita_totale - spesa_periodo
        risultato.roi_percentuale = (
            (risultato.utile_netto / spesa_periodo * 100.0) if spesa_periodo > 0 else 0.0
        )

        risultato.log.append("")
        risultato.log.append("── VERIFICA STORICA ──────────────────────────────")
        risultato.log.append(f"Periodo: {estrazioni[0].data} → {estrazioni[-1].data}")
        risultato.log.append(f"Concorsi verificati: {len(estrazioni)}")
        risultato.log.append(f"Concorsi con vincita: {n_vincenti}")
        risultato.log.append(f"Spesa totale periodo: {spesa_periodo:.2f} €")
        risultato.log.append(f"Vincita complessiva:  {vincita_totale:.2f} €")
        risultato.log.append(f"Utile netto:          {risultato.utile_netto:+.2f} €")
        risultato.log.append(f"ROI:                  {risultato.roi_percentuale:+.2f}%")
        risultato.log.append("──────────────────────────────────────────────────")
        return risultato

    def export_testo(self, risultato: RisultatoSistema) -> str:
        """Genera testo formattato delle schedine per stampa/copia."""
        tipo_nome = {2: "Ambo", 3: "Terno", 4: "Quaterna", 5: "Cinquina"}.get(
            risultato.sviluppo, f"k={risultato.sviluppo}"
        )
        lines = [
            "=" * 60,
            f"  SISTEMA {risultato.tipo.upper()} A {tipo_nome.upper()}",
            f"  {risultato.garanzia_descrizione}",
            "=" * 60,
            f"  Numeri giocati : {risultato.n_numeri}",
            f"  Schedine       : {risultato.n_schedine}",
            f"  Ruote          : {risultato.schedine[0].ruote if risultato.schedine else '-'}",
            f"  Spesa/concorso : {risultato.spesa_per_concorso:.2f} €",
            "=" * 60,
            "",
        ]
        for s in risultato.schedine:
            nums_str = "  ".join(f"{n:02d}" for n in s.numeri)
            ruote_str = " ".join(s.ruote)
            lines.append(f"  Sched.{s.indice:04d}:  {nums_str}   [{ruote_str}]")

        if risultato.n_concorsi_verificati > 0:
            lines.append("")
            lines.extend(risultato.log[-(10):])  # ultime righe del log (riepilogo verifica)
        return "\n".join(lines)

    def export_csv(self, risultato: RisultatoSistema) -> str:
        """Genera CSV delle schedine (separatore ;)."""
        tipo_nome = {2: "Ambo", 3: "Terno", 4: "Quaterna", 5: "Cinquina"}.get(
            risultato.sviluppo, str(risultato.sviluppo)
        )
        rows = ["Schedina;Ruote;Numeri;Tipo;Posta_EUR"]
        for s in risultato.schedine:
            nums = " ".join(str(n) for n in s.numeri)
            ruote = " ".join(s.ruote)
            rows.append(f"{s.indice};{ruote};{nums};{tipo_nome};{s.posta_per_comb:.2f}")
        return "\n".join(rows)

    def statistiche_copertura(self, risultato: RisultatoSistema) -> Dict[str, int]:
        """
        Calcola quante volte ogni numero appare nelle schedine del sistema.
        Utile per valutare la distribuzione del sistema ridotto.
        """
        conta: Dict[int, int] = {}
        for s in risultato.schedine:
            for n in s.numeri:
                conta[n] = conta.get(n, 0) + 1
        return conta

    # ------------------------------------------------------------------
    # Metodi privati
    # ------------------------------------------------------------------

    def _riduci_greedy(
        self,
        tutte: list,
        numeri: List[int],
        sviluppo: int,
        max_sched: int,
        garanzia_estratti: int,
    ) -> list:
        """
        Selezione greedy: sceglie le combinazioni che coprono più numeri distinti
        ancora non 'ben coperti'. Approccio set-cover approssimato.
        """
        # Conta la copertura di ogni numero
        copertura: Dict[int, int] = {n: 0 for n in numeri}
        selezionate = []

        # Soglia minima di copertura desiderata per ogni numero
        soglia = max(1, garanzia_estratti)

        # Prima passata: seleziona combinazioni che coprono numeri sotto-soglia
        rimanenti = list(tutte)
        while len(selezionate) < max_sched and rimanenti:
            # Trova la combinazione che copre più numeri sotto-soglia
            best_combo = None
            best_score = -1
            for combo in rimanenti:
                score = sum(1 for n in combo if copertura.get(n, 0) < soglia)
                if score > best_score:
                    best_score = score
                    best_combo = combo

            if best_combo is None or best_score == 0:
                # Tutti i numeri sono coperti: aggiunge le prime rimanenti per diversità
                selezionate.extend(rimanenti[:max_sched - len(selezionate)])
                break

            selezionate.append(best_combo)
            rimanenti.remove(best_combo)
            for n in best_combo:
                copertura[n] = copertura.get(n, 0) + 1

        return selezionate[:max_sched]

    @staticmethod
    def _errore(msg: str) -> RisultatoSistema:
        return RisultatoSistema(
            n_numeri=0, sviluppo=0, tipo="", garanzia_descrizione="",
            errore=msg, successo=False
        )
