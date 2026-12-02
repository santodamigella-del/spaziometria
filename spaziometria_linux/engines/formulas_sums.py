"""
engines/formulas_sums.py
Motore per formule sommative, differenziali, condizioni numerologiche
e generazione di pronostici (ambate, ambi, quartine).
"""

import re
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Any, Callable
from core.models import Estrazione, RUOTE_STANDARD, normalize_ruota
from core.math_utils import (
    fuori90, distanza_ciclometrica, figura, cadenza, decina,
    vertibile, diametrale, diametrale_in_decina, complemento_90, complemento_91
)


@dataclass
class TermineFormula:
    """Rappresenta un elemento della formula (estratto o costante) con il suo segno."""
    segno: str                         # "+" o "-"
    is_costante: bool = False
    valore_costante: int = 0
    posizione: int = 1                 # 1..5
    ruota: str = "BA"                  # Sigla ruota


@dataclass
class CondizioneRegola:
    """
    Rappresenta un vincolo condizionale per l'attivazione della previsione:
    es. figura(1 BA) == 9, parità(1 BA) == 'pari', distanza(1 BA, 2 BA) == 45, ecc.
    """
    tipo: str                          # "figura", "cadenza", "decina", "parita", "distanza", "nessuna"
    ruota_1: str = "BA"
    pos_1: int = 1
    ruota_2: Optional[str] = None      # Per condizioni di confronto o distanza
    pos_2: Optional[int] = None
    valore_atteso: Optional[int] = None # Valore fisso (es. figura 9)
    operatore: str = "=="              # "==", "!=", ">", "<"


@dataclass
class PrevisioneFormula:
    """Rappresenta il pronostico generato da una formula in una data estrazione."""
    id_concorso: int
    ruote_gioco: List[str]
    ambata: int
    abbinamenti: List[int]             # Numeri per ambo secco o terzina
    descrizione_regola: str = ""


class FormulaEvaluator:
    """
    Valutatore sicuro di espressioni sommative e condizioni per il Lotto.
    Parsing di sintassi del tipo: '1 BA + 2 MI + 15' oppure '1° BA - 5° FI'.
    """

    @staticmethod
    def parse_expression(expr_str: str) -> List[TermineFormula]:
        """
        Interpreta una stringa di formula in una lista di TermineFormula.
        Esempi supportati:
            '1 BA + 2 MI + 15'
            '1° BA - 5° VE'
            '10 + 1BA'
        """
        clean = expr_str.strip().replace("°", "").upper()
        # Tokenizza preservando segni + e -
        # Pattern per trovare [segno] [numero/ruota o costante]
        pattern = r"([+-]?\s*(?:\d+\s+[A-Z]{2}|\d+[A-Z]{2}|\d+))"
        raw_tokens = re.findall(pattern, clean)

        termini: List[TermineFormula] = []

        for tok in raw_tokens:
            tok = tok.strip()
            if not tok:
                continue

            segno = "+"
            if tok.startswith("-"):
                segno = "-"
                tok = tok[1:].strip()
            elif tok.startswith("+"):
                tok = tok[1:].strip()

            # Caso 1: costante numerica pura (es. "15", "45")
            if tok.isdigit():
                termini.append(TermineFormula(segno=segno, is_costante=True, valore_costante=int(tok)))
                continue

            # Caso 2: Posizione e Ruota (es. "1 BA", "1BA", "5 VE")
            m = re.match(r"^(\d+)\s*([A-Z]{2})$", tok)
            if m:
                pos = int(m.group(1))
                r = normalize_ruota(m.group(2))
                if r and 1 <= pos <= 5:
                    termini.append(TermineFormula(segno=segno, is_costante=False, posizione=pos, ruota=r))
                    continue

        return termini

    @staticmethod
    def eval_terms(termini: List[TermineFormula], estrazione: Estrazione) -> int:
        """Calcola il valore totale dei termini applicando fuori90 al risultato finale."""
        accum = 0
        for t in termini:
            if t.is_costante:
                val = t.valore_costante
            else:
                nums = estrazione.get_numeri(t.ruota)
                if len(nums) >= t.posizione:
                    val = nums[t.posizione - 1]
                else:
                    val = 0

            if t.segno == "-":
                accum -= val
            else:
                accum += val

        return fuori90(accum)

    @staticmethod
    def check_condition(cond: CondizioneRegola, estrazione: Estrazione) -> bool:
        """Verifica se la condizione specificata è soddisfatta nell'estrazione."""
        if cond.tipo == "nessuna":
            return True

        nums1 = estrazione.get_numeri(cond.ruota_1)
        if len(nums1) < cond.pos_1:
            return False
        val1 = nums1[cond.pos_1 - 1]

        if cond.tipo == "figura":
            fig1 = figura(val1)
            if cond.ruota_2 and cond.pos_2:
                nums2 = estrazione.get_numeri(cond.ruota_2)
                fig2 = figura(nums2[cond.pos_2 - 1]) if len(nums2) >= cond.pos_2 else -1
                return fig1 == fig2 if cond.operatore == "==" else fig1 != fig2
            elif cond.valore_atteso is not None:
                return fig1 == cond.valore_atteso if cond.operatore == "==" else fig1 != cond.valore_atteso

        elif cond.tipo == "cadenza":
            cad1 = cadenza(val1)
            if cond.valore_atteso is not None:
                return cad1 == cond.valore_atteso if cond.operatore == "==" else cad1 != cond.valore_atteso

        elif cond.tipo == "decina":
            dec1 = decina(val1)
            if cond.valore_atteso is not None:
                return dec1 == cond.valore_atteso if cond.operatore == "==" else dec1 != cond.valore_atteso

        elif cond.tipo == "parita":
            # 0 = pari, 1 = dispari
            is_pari = (val1 % 2 == 0)
            target_pari = (cond.valore_atteso == 0)
            return is_pari == target_pari

        elif cond.tipo == "distanza":
            if cond.ruota_2 and cond.pos_2:
                nums2 = estrazione.get_numeri(cond.ruota_2)
                val2 = nums2[cond.pos_2 - 1] if len(nums2) >= cond.pos_2 else 0
                d = distanza_ciclometrica(val1, val2)
                if cond.valore_atteso is not None:
                    return d == cond.valore_atteso if cond.operatore == "==" else d != cond.valore_atteso

        return True


class RegolaSommativa:
    """
    Rappresenta una regola completa di calcolo sommativo:
    - Espressione per l'ambata principale
    - Espressioni per gli abbinamenti ambo (o derivazioni: vertibile, diametrale)
    - Condizione di attivazione opzionale
    - Ruote di gioco
    """

    def __init__(
        self,
        nome: str,
        expr_ambata: str,
        ruote_gioco: List[str],
        condizione: Optional[CondizioneRegola] = None,
        expr_abbinamenti: Optional[List[str]] = None,
        usa_vertibile: bool = True,
        usa_diametrale: bool = True
    ):
        self.nome = nome
        self.expr_ambata = expr_ambata
        self.termini_ambata = FormulaEvaluator.parse_expression(expr_ambata)
        self.ruote_gioco = [normalize_ruota(r) for r in ruote_gioco if normalize_ruota(r)]
        self.condizione = condizione or CondizioneRegola(tipo="nessuna")
        self.expr_abbinamenti = expr_abbinamenti or []
        self.termini_abbinamenti = [FormulaEvaluator.parse_expression(e) for e in self.expr_abbinamenti]
        self.usa_vertibile = usa_vertibile
        self.usa_diametrale = usa_diametrale

    def applica(self, estrazione: Estrazione) -> Optional[PrevisioneFormula]:
        """Applica la regola all'estrazione: restituisce PrevisioneFormula se la condizione è verificata."""
        if not FormulaEvaluator.check_condition(self.condizione, estrazione):
            return None

        ambata = FormulaEvaluator.eval_terms(self.termini_ambata, estrazione)
        abbinamenti: List[int] = []

        # Valuta abbinamenti da formule esplicite
        for term_abb in self.termini_abbinamenti:
            val_abb = FormulaEvaluator.eval_terms(term_abb, estrazione)
            if val_abb != ambata and val_abb not in abbinamenti:
                abbinamenti.append(val_abb)

        # Aggiunge vertibile e diametrale se richiesti
        if self.usa_vertibile:
            v = vertibile(ambata)
            if v != ambata and v not in abbinamenti:
                abbinamenti.append(v)

        if self.usa_diametrale:
            d = diametrale(ambata)
            if d != ambata and d not in abbinamenti:
                abbinamenti.append(d)

        return PrevisioneFormula(
            id_concorso=estrazione.id_concorso,
            ruote_gioco=self.ruote_gioco,
            ambata=ambata,
            abbinamenti=abbinamenti,
            descrizione_regola=self.nome
        )
