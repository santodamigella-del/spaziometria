"""
engines/pyramid.py
Motore per il calcolo della Piramidazione a 90 e delle Piramidi Ciclometriche,
ispirato alle funzioni storiche di Spaziometria (LuigiB).
"""

from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional, Tuple, Dict
from core.models import ArchivioLotto, Estrazione, EsitoColpo, RUOTE_STANDARD, normalize_ruota
from core.math_utils import fuori90, distanza_ciclometrica, vertibile, diametrale


@dataclass
class LivelloPiramide:
    """Rappresenta un singolo piano orizzontale della piramide numerica."""
    livello: int            # 0 = base, 1, 2, ..., N = vertice
    numeri: List[int]       # Numeri che compongono il piano


@dataclass
class RisultatoPiramide:
    """Rappresenta l'intera struttura piramidale calcolata con i pronostici derivati."""
    numeri_base: List[int]
    modalita: str           # "Sommativa 90", "Distanza Ciclometrica", "Cabalistica (Cifre)"
    livelli: List[LivelloPiramide]
    vertice: int            # Il numero in cima alla piramide (Capogioco / Ambata)
    penultimo_livello: List[int]  # I 2 numeri alla base del vertice (Ambo Base)
    ambata_consigliata: int
    ambo_consigliato: Tuple[int, int]
    terzina_consigliata: List[int]
    esito_verifica: Optional[EsitoColpo] = None
    ruota_riferimento: Optional[str] = None
    concorso_riferimento: Optional[int] = None
    data_riferimento: Optional[date] = None


class PyramidEngine:
    """
    Motore analitico per la generazione e verifica delle piramidi a 90.
    Supporta piramidazione sommativa classica (somma coppie fuori 90),
    differenziale ciclometrica e cabalistica a cifre.
    """

    def __init__(self, archivio: Optional[ArchivioLotto] = None):
        self.archivio = archivio

    @staticmethod
    def calcola_piramide(
        numeri_base: List[int],
        modalita: str = "Sommativa 90"
    ) -> RisultatoPiramide:
        """
        Calcola la piramide a gradoni a partire da una sequenza iniziale di numeri (minimo 2 numeri).
        """
        if not numeri_base or len(numeri_base) < 2:
            raise ValueError("Per costruire una piramide occorrono almeno 2 numeri di base.")

        # Normalizza numeri base 1..90
        base_pulita = [fuori90(n) for n in numeri_base if n > 0]
        if len(base_pulita) < 2:
            raise ValueError("Numeri di base non validi.")

        livelli: List[LivelloPiramide] = []
        livello_corrente = list(base_pulita)
        livelli.append(LivelloPiramide(livello=0, numeri=list(livello_corrente)))

        idx_livello = 1
        while len(livello_corrente) > 1:
            prossimo_livello: List[int] = []
            for i in range(len(livello_corrente) - 1):
                n1 = livello_corrente[i]
                n2 = livello_corrente[i + 1]

                if modalita == "Distanza Ciclometrica":
                    val = distanza_ciclometrica(n1, n2)
                    if val == 0:
                        val = 90
                elif modalita == "Cabalistica (Cifre)":
                    # Somma delle cifre ridotta a una cifra o modulo 90
                    val = fuori90((n1 % 10 + n1 // 10) + (n2 % 10 + n2 // 10))
                else:
                    # Sommativa classica con regola del Fuori 90
                    val = fuori90(n1 + n2)

                prossimo_livello.append(val)

            livelli.append(LivelloPiramide(livello=idx_livello, numeri=list(prossimo_livello)))
            livello_corrente = prossimo_livello
            idx_livello += 1

        vertice = livello_corrente[0]
        penultimo = livelli[-2].numeri if len(livelli) >= 2 else [vertice]

        # Pronostici classici ricavati dalla piramide:
        # Ambata: il vertice
        # Ambo principale: il vertice con il suo vertibile (o il suo diametrale se vertice è gemello)
        v_ambata = vertice
        v_secondario = vertibile(vertice)
        if v_secondario == v_ambata:
            v_secondario = diametrale(vertice)

        ambo_consigliato = tuple(sorted((v_ambata, v_secondario)))
        # Terzina: vertice + i 2 numeri del penultimo livello (se diversi)
        terzina_set = {v_ambata, v_secondario}
        for p in penultimo:
            if len(terzina_set) < 3 and p not in terzina_set:
                terzina_set.add(p)
        while len(terzina_set) < 3:
            terzina_set.add(fuori90(v_ambata + 1))

        return RisultatoPiramide(
            numeri_base=base_pulita,
            modalita=modalita,
            livelli=livelli,
            vertice=vertice,
            penultimo_livello=penultimo,
            ambata_consigliata=v_ambata,
            ambo_consigliato=ambo_consigliato,
            terzina_consigliata=sorted(list(terzina_set))
        )

    def piramide_da_estrazione(
        self,
        ruota: str,
        id_concorso_o_idx: Optional[int] = None,
        modalita: str = "Sommativa 90",
        colpi_verifica: int = 9
    ) -> RisultatoPiramide:
        """
        Calcola la piramide sui 5 estratti di una ruota a un concorso specifico,
        con verifica automatica dell'esito nei colpi successivi se presenti nell'archivio.
        """
        if not self.archivio or len(self.archivio) == 0:
            raise ValueError("Archivio non presente.")

        r = normalize_ruota(ruota) or "BA"
        tot = len(self.archivio)

        if id_concorso_o_idx is None:
            idx = tot - 1
        elif id_concorso_o_idx >= 1000:
            idx = tot - 1
            for i, est in enumerate(self.archivio.estrazioni):
                if est.id_concorso == id_concorso_o_idx:
                    idx = i
                    break
        else:
            idx = max(0, min(tot - 1, id_concorso_o_idx))

        est = self.archivio[idx]
        estratti = list(est.get_numeri(r))
        if len(estratti) < 2:
            raise ValueError(f"Estrazione non disponibile per la ruota {r} al concorso {est.id_concorso}.")

        ris = self.calcola_piramide(estratti, modalita=modalita)
        ris.ruota_riferimento = r
        ris.concorso_riferimento = est.id_concorso
        ris.data_riferimento = est.data

        # Verifica retroattiva nei successivi colpi
        subseq = self.archivio.get_subsequent_extractions(idx, colpi_verifica)
        numeri_in_gioco = set(ris.terzina_consigliata)
        esito = EsitoColpo(positivo=False, tipo_sortita="In corso" if len(subseq) < colpi_verifica else "Negativo")

        for c_idx, sub_est in enumerate(subseq, 1):
            nums_sub = set(sub_est.get_numeri(r))
            presi = numeri_in_gioco.intersection(nums_sub)
            if presi:
                tipo = "Ambata" if len(presi) == 1 else ("Ambo" if len(presi) == 2 else "Terno")
                esito = EsitoColpo(
                    positivo=True,
                    colpo=c_idx,
                    data_esito=sub_est.data,
                    ruota_esito=r,
                    numeri_usciti=sorted(list(presi)),
                    tipo_sortita=tipo
                )
                break

        ris.esito_verifica = esito
        return ris
