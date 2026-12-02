"""
core/models.py
Modelli dati e strutture per Spaziometria e Ciclometria.
"""

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Tuple, Optional, Any


RUOTE_STANDARD: List[str] = ["BA", "CA", "FI", "GE", "MI", "NA", "PA", "RM", "TO", "VE", "NZ"]
RUOTE_TUTTE: List[str] = RUOTE_STANDARD.copy()

RUOTE_NOMI: Dict[str, str] = {
    "BA": "Bari",
    "CA": "Cagliari",
    "FI": "Firenze",
    "GE": "Genova",
    "MI": "Milano",
    "NA": "Napoli",
    "PA": "Palermo",
    "RM": "Roma",
    "TO": "Torino",
    "VE": "Venezia",
    "NZ": "Nazionale"
}

RUOTE_ALIASES: Dict[str, str] = {
    "BARI": "BA", "BA": "BA",
    "CAGLIARI": "CA", "CA": "CA",
    "FIRENZE": "FI", "FI": "FI",
    "GENOVA": "GE", "GE": "GE",
    "MILANO": "MI", "MI": "MI",
    "NAPOLI": "NA", "NA": "NA",
    "PALERMO": "PA", "PA": "PA",
    "ROMA": "RM", "RM": "RM", "RO": "RM",
    "TORINO": "TO", "TO": "TO",
    "VENEZIA": "VE", "VE": "VE",
    "NAZIONALE": "NZ", "NZ": "NZ", "NAZ": "NZ", "RN": "NZ",
    "RUOTA NAZIONALE": "NZ", "NAZ.": "NZ", "TT": "TUTTE"
}


def normalize_ruota(ruota_raw: str) -> Optional[str]:
    """Normalizza il nome o sigla della ruota a due caratteri standard (es. 'Bari' -> 'BA')."""
    clean = ruota_raw.strip().upper()
    return RUOTE_ALIASES.get(clean, clean if clean in RUOTE_STANDARD else None)


@dataclass(frozen=True)
class Ruota:
    sigla: str
    nome: str

    @property
    def is_nazionale(self) -> bool:
        return self.sigla == "NZ"


@dataclass(frozen=True)
class Figura:
    """Rappresenta una figura numerologica (1..9) con i relativi numeri appartenenti."""
    valore: int  # 1..9

    @property
    def numeri(self) -> Tuple[int, ...]:
        """Restituisce la decina/serie di 10 numeri con questa figura."""
        return tuple(n for n in range(1, 91) if ((n - 1) % 9 + 1) == self.valore)


@dataclass
class EsitoColpo:
    """Rappresenta l'esito della verifica di una previsione nei colpi successivi."""
    positivo: bool = False
    colpo: Optional[int] = None           # 1..k colpo di sortita
    data_esito: Optional[date] = None
    ruota_esito: Optional[str] = None
    numeri_usciti: List[int] = field(default_factory=list)
    tipo_sortita: str = ""                # "Ambata", "Ambo", "Terno", "Negativo"


Esito = EsitoColpo


@dataclass
class SegnaleCiclometrico:
    """
    Rappresenta una struttura geometrica o ciclometrica individuata nel quadro estrazionale.
    """
    tipo: str                                 # "Distanze Uguali", "Triangolo Isoscele", "Rettangolo Ciclometrico", ecc.
    id_concorso: int
    data: date
    ruote: List[str]                          # Ruote coinvolte
    estratti_dettaglio: List[Tuple[str, int, int]] # (ruota, posizione 1..5, numero 1..90)
    numeri: List[int]                         # Vertici o numeri della configurazione
    distanze: List[int]                       # Distanze tra vertici
    chiusure: List[int]                       # Numeri pronosticati (ambata o numeri di chiusura)
    dettaglio: str = ""                       # Descrizione testuale
    esito: Optional[EsitoColpo] = None        # Esito nei successivi k colpi


Segnale = SegnaleCiclometrico


@dataclass
class Estrazione:
    """
    Rappresenta una singola estrazione del Lotto su tutte le ruote.
    """
    id_concorso: int
    data: date
    # Mappa sigla ruota -> tupla di 5 estratti (1..90)
    ruote: Dict[str, Tuple[int, int, int, int, int]] = field(default_factory=dict)

    def get_numeri(self, ruota: str) -> Tuple[int, ...]:
        r = normalize_ruota(ruota)
        return self.ruote.get(r, ())

    def has_numero(self, ruota: str, num: int) -> bool:
        return num in self.get_numeri(ruota)

    def has_ambo(self, ruota: str, n1: int, n2: int) -> bool:
        nums = self.get_numeri(ruota)
        return (n1 in nums) and (n2 in nums)

    def get_posizione(self, ruota: str, num: int) -> Optional[int]:
        """Restituisce la posizione dell'estratto (1..5) se presente, altrimenti None."""
        nums = self.get_numeri(ruota)
        try:
            return nums.index(num) + 1
        except ValueError:
            return None


class ArchivioLotto:
    """
    Gestione rapida e indicizzata dell'archivio storico delle estrazioni.
    Include indici invertiti per ricerca istantanea di frequenze, ritardi e colpi successivi.
    """
    def __init__(self, estrazioni: Optional[List[Estrazione]] = None):
        self.estrazioni: List[Estrazione] = []
        self._index_by_concorso: Dict[int, int] = {}
        self._index_by_date: Dict[date, int] = {}
        # (ruota, numero) -> lista di (indice_estrazione, posizione_1_to_5)
        self._occ_index: Dict[Tuple[str, int], List[Tuple[int, int]]] = {}

        if estrazioni:
            self.set_estrazioni(estrazioni)

    def set_estrazioni(self, estrazioni: List[Estrazione]):
        """Imposta e indicizza le estrazioni garantendo l'ordine cronologico."""
        # Ordina per data e poi per concorso
        self.estrazioni = sorted(estrazioni, key=lambda e: (e.data, e.id_concorso))
        self._rebuild_indices()

    def _rebuild_indices(self):
        self._index_by_concorso.clear()
        self._index_by_date.clear()
        self._occ_index.clear()

        for idx, est in enumerate(self.estrazioni):
            self._index_by_concorso[est.id_concorso] = idx
            self._index_by_date[est.data] = idx

            for r, numeri in est.ruote.items():
                for pos_0, num in enumerate(numeri):
                    key = (r, num)
                    if key not in self._occ_index:
                        self._occ_index[key] = []
                    self._occ_index[key].append((idx, pos_0 + 1))

    def __len__(self) -> int:
        return len(self.estrazioni)

    def __getitem__(self, idx: int) -> Estrazione:
        return self.estrazioni[idx]

    def get_by_index(self, idx: int) -> Optional[Estrazione]:
        if 0 <= idx < len(self.estrazioni):
            return self.estrazioni[idx]
        return None

    def get_by_concorso(self, concorso: int) -> Optional[Estrazione]:
        idx = self._index_by_concorso.get(concorso)
        if idx is not None:
            return self.estrazioni[idx]
        return None

    def get_by_date(self, d: date) -> Optional[Estrazione]:
        idx = self._index_by_date.get(d)
        if idx is not None:
            return self.estrazioni[idx]
        return None

    def get_index_for_concorso(self, concorso: int) -> Optional[int]:
        return self._index_by_concorso.get(concorso)

    def get_index_by_concorso(self, concorso: int) -> Optional[int]:
        """Alias di get_index_for_concorso per compatibilità."""
        return self._index_by_concorso.get(concorso)

    def find_occurrences(
        self,
        num: int,
        ruote: Optional[List[str]] = None,
        posizione: Optional[int] = None,
        start_idx: int = 0,
        end_idx: Optional[int] = None
    ) -> List[Tuple[int, str, int]]:
        """
        Cerca tutte le occorrenze di un numero nell'intervallo di indici indicato.
        Restituisce una lista ordinata di tuple: (indice_estrazione, ruota, posizione_1_to_5).
        """
        results: List[Tuple[int, str, int]] = []
        target_ruote = ruote if ruote is not None else RUOTE_STANDARD
        max_idx = end_idx if end_idx is not None else len(self.estrazioni) - 1

        for r in target_ruote:
            r_norm = normalize_ruota(r)
            if not r_norm:
                continue
            key = (r_norm, num)
            occ_list = self._occ_index.get(key, [])
            for idx, pos in occ_list:
                if start_idx <= idx <= max_idx:
                    if posizione is None or pos == posizione:
                        results.append((idx, r_norm, pos))

        results.sort(key=lambda x: (x[0], x[1]))
        return results

    def find_pair_occurrences(
        self,
        n1: int,
        n2: int,
        ruote: Optional[List[str]] = None,
        start_idx: int = 0,
        end_idx: Optional[int] = None
    ) -> List[Tuple[int, str]]:
        """
        Cerca tutte le occorrenze di un ambo (n1, n2 sulla stessa ruota).
        Restituisce lista di: (indice_estrazione, ruota).
        """
        results: List[Tuple[int, str]] = []
        target_ruote = ruote if ruote is not None else RUOTE_STANDARD
        max_idx = end_idx if end_idx is not None else len(self.estrazioni) - 1

        for r in target_ruote:
            r_norm = normalize_ruota(r)
            if not r_norm:
                continue
            occ1 = {idx for idx, _ in self._occ_index.get((r_norm, n1), []) if start_idx <= idx <= max_idx}
            occ2 = {idx for idx, _ in self._occ_index.get((r_norm, n2), []) if start_idx <= idx <= max_idx}
            common = occ1.intersection(occ2)
            for idx in sorted(common):
                results.append((idx, r_norm))

        results.sort(key=lambda x: (x[0], x[1]))
        return results

    def get_subsequent_extractions(self, start_idx: int, k_colpi: int) -> List[Estrazione]:
        """Restituisce le successive k estrazioni a partire da start_idx + 1."""
        first = start_idx + 1
        last = min(first + k_colpi, len(self.estrazioni))
        if first >= len(self.estrazioni):
            return []
        return self.estrazioni[first:last]
