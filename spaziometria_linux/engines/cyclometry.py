"""
engines/cyclometry.py
Motore Spaziometrico e Ciclometrico per l'individuazione di strutture geometriche
nel quadro estrazionale (1..90) e calcolo delle relative chiusure e previsioni.
"""

from typing import List, Tuple, Dict, Optional, Set
from datetime import date
from core.models import (
    ArchivioLotto, Estrazione, SegnaleCiclometrico, EsitoColpo,
    RUOTE_STANDARD, normalize_ruota
)
from core.math_utils import (
    fuori90, distanza_ciclometrica, somma_ciclometrica, differenza_ciclometrica,
    punti_medi_ciclometrici, diametrale, vertibile, simmetrico
)


class CyclometryEngine:
    """
    Motore specializzato nell'analisi di figure geometriche sul cerchio ciclometrico a 90 punti:
    - Distanze uguali / Isometrie
    - Triangoli ciclometrici (equilateri, isosceli)
    - Quadrati e Rettangoli ciclometrici
    - Simmetrie assiali e diametrali
    - Trapezi ciclometrici
    """

    def __init__(self, archivio: ArchivioLotto):
        self.archivio = archivio

    def cerca_distanze_uguali(
        self,
        distanza_target: Optional[int] = None,
        ruote: Optional[List[str]] = None,
        isotopia: bool = False,
        start_idx: int = 0,
        end_idx: Optional[int] = None,
        colpi_verifica: int = 9
    ) -> List[SegnaleCiclometrico]:
        """
        Cerca coppie di estratti su due ruote diverse con identica distanza ciclometrica.
        Se isotopia è True, richiede che le due coppie occupino le stesse posizioni estrattive.
        """
        risultati: List[SegnaleCiclometrico] = []
        target_ruote = [normalize_ruota(r) for r in (ruote or RUOTE_STANDARD) if normalize_ruota(r)]
        max_idx = end_idx if end_idx is not None else len(self.archivio) - 1

        for idx in range(start_idx, max_idx + 1):
            est = self.archivio[idx]

            # Analizza tutte le coppie di ruote selezionate
            for i in range(len(target_ruote)):
                r1 = target_ruote[i]
                nums1 = est.get_numeri(r1)
                if len(nums1) < 5:
                    continue

                for j in range(i + 1, len(target_ruote)):
                    r2 = target_ruote[j]
                    nums2 = est.get_numeri(r2)
                    if len(nums2) < 5:
                        continue

                    # Esamina coppie di posizioni su r1
                    for p1_a in range(5):
                        for p1_b in range(p1_a + 1, 5):
                            n1_a, n1_b = nums1[p1_a], nums1[p1_b]
                            d1 = distanza_ciclometrica(n1_a, n1_b)

                            if distanza_target is not None and d1 != distanza_target:
                                continue

                            # Esamina coppie di posizioni su r2
                            for p2_a in range(5):
                                for p2_b in range(p2_a + 1, 5):
                                    if isotopia and (p1_a != p2_a or p1_b != p2_b):
                                        continue

                                    n2_a, n2_b = nums2[p2_a], nums2[p2_b]
                                    d2 = distanza_ciclometrica(n2_a, n2_b)

                                    if d1 == d2 and d1 > 0:
                                        # Calcolo chiusura armonica / somma comune
                                        somma1 = somma_ciclometrica(n1_a, n1_b)
                                        somma2 = somma_ciclometrica(n2_a, n2_b)
                                        somma_comune = somma_ciclometrica(somma1, somma2)
                                        chiusura_ambata = punti_medi_ciclometrici(somma1, somma2)[0]
                                        chiusure = [chiusura_ambata, diametrale(chiusura_ambata)]

                                        segnale = SegnaleCiclometrico(
                                            tipo="Distanze Uguali",
                                            id_concorso=est.id_concorso,
                                            data=est.data,
                                            ruote=[r1, r2],
                                            estratti_dettaglio=[
                                                (r1, p1_a + 1, n1_a),
                                                (r1, p1_b + 1, n1_b),
                                                (r2, p2_a + 1, n2_a),
                                                (r2, p2_b + 1, n2_b),
                                            ],
                                            numeri=[n1_a, n1_b, n2_a, n2_b],
                                            distanze=[d1, d2],
                                            chiusure=chiusure,
                                            dettaglio=f"Isometria D={d1} su {r1} ({n1_a}-{n1_b}) e {r2} ({n2_a}-{n2_b})"
                                                     + (" [Isotopa]" if (p1_a == p2_a and p1_b == p2_b) else "")
                                        )

                                        if colpi_verifica > 0:
                                            self._verifica_esito(segnale, idx, colpi_verifica)

                                        risultati.append(segnale)

        return risultati

    def cerca_triangoli(
        self,
        tipo_triangolo: str = "Tutti",  # "Tutti", "Equilatero", "Isoscele"
        ruote: Optional[List[str]] = None,
        start_idx: int = 0,
        end_idx: Optional[int] = None,
        colpi_verifica: int = 9
    ) -> List[SegnaleCiclometrico]:
        """
        Cerca configurazioni triangolari su 2 ruote (es. ambo su Ruota 1 e singolo su Ruota 2).
        - Equilatero: tutti e 3 i lati hanno distanza ciclometrica 30 (es. 10-40-70).
        - Isoscele: almeno due lati di uguale distanza.
        """
        risultati: List[SegnaleCiclometrico] = []
        target_ruote = [normalize_ruota(r) for r in (ruote or RUOTE_STANDARD) if normalize_ruota(r)]
        max_idx = end_idx if end_idx is not None else len(self.archivio) - 1

        for idx in range(start_idx, max_idx + 1):
            est = self.archivio[idx]

            for i in range(len(target_ruote)):
                r1 = target_ruote[i]
                nums1 = est.get_numeri(r1)
                if len(nums1) < 5:
                    continue

                for j in range(len(target_ruote)):
                    if i == j:
                        continue
                    r2 = target_ruote[j]
                    nums2 = est.get_numeri(r2)
                    if len(nums2) < 5:
                        continue

                    # 2 numeri su r1 (ambo base) e 1 numero su r2 (vertice)
                    for p1_a in range(5):
                        for p1_b in range(p1_a + 1, 5):
                            n1_a, n1_b = nums1[p1_a], nums1[p1_b]
                            d_base = distanza_ciclometrica(n1_a, n1_b)

                            for p2 in range(5):
                                n2 = nums2[p2]
                                if n2 == n1_a or n2 == n1_b:
                                    continue

                                d_lato1 = distanza_ciclometrica(n1_a, n2)
                                d_lato2 = distanza_ciclometrica(n1_b, n2)

                                is_equilatero = (d_base == 30 and d_lato1 == 30 and d_lato2 == 30)
                                is_isoscele = (d_lato1 == d_lato2) or (d_base == d_lato1) or (d_base == d_lato2)

                                match = False
                                tipo_str = ""
                                chiusure: List[int] = []

                                if is_equilatero and tipo_triangolo in ("Tutti", "Equilatero"):
                                    match = True
                                    tipo_str = "Triangolo Equilatero"
                                    # Chiusura: centro ciclometrico o punti intermedi
                                    chiusure = [diametrale(n2), punti_medi_ciclometrici(n1_a, n1_b)[0]]
                                elif is_isoscele and not is_equilatero and tipo_triangolo in ("Tutti", "Isoscele"):
                                    match = True
                                    tipo_str = "Triangolo Isoscele"
                                    # Calcolo 4° vertice per completamento a quadrilatero armonico
                                    # Se d_lato1 == d_lato2, il vertice è n2 e la base è n1_a - n1_b
                                    if d_lato1 == d_lato2:
                                        # N4 tale che n2 + N4 = n1_a + n1_b
                                        chiusura_4v = fuori90(n1_a + n1_b - n2)
                                    else:
                                        chiusura_4v = diametrale(n2)
                                    chiusure = [chiusura_4v, diametrale(chiusura_4v)]

                                if match:
                                    segnale = SegnaleCiclometrico(
                                        tipo=tipo_str,
                                        id_concorso=est.id_concorso,
                                        data=est.data,
                                        ruote=[r1, r2],
                                        estratti_dettaglio=[
                                            (r1, p1_a + 1, n1_a),
                                            (r1, p1_b + 1, n1_b),
                                            (r2, p2 + 1, n2)
                                        ],
                                        numeri=[n1_a, n1_b, n2],
                                        distanze=[d_base, d_lato1, d_lato2],
                                        chiusure=chiusure,
                                        dettaglio=f"{tipo_str}: {r1}({n1_a},{n1_b}) e {r2}({n2}) - lati ({d_base}, {d_lato1}, {d_lato2})"
                                    )

                                    if colpi_verifica > 0:
                                        self._verifica_esito(segnale, idx, colpi_verifica)

                                    risultati.append(segnale)

        return risultati

    def cerca_rettangoli_quadrati(
        self,
        tipo_figura: str = "Tutti",  # "Tutti", "Rettangolo", "Quadrato"
        ruote: Optional[List[str]] = None,
        isotopia: bool = False,
        start_idx: int = 0,
        end_idx: Optional[int] = None,
        colpi_verifica: int = 9
    ) -> List[SegnaleCiclometrico]:
        """
        Cerca quadrilateri ciclometrici (Rettangoli o Quadrati) formati da due ambi su due ruote distinte.
        - Rettangolo: lati opposti uguali ciclometricamente (d(A,B) == d(C,D) e d(A,C) == d(B,D)).
        - Quadrato: tutti e 4 i lati consecutivi uguali.
        - Chiusura: somme diagonali, punti medi o vertici mancanti.
        """
        risultati: List[SegnaleCiclometrico] = []
        target_ruote = [normalize_ruota(r) for r in (ruote or RUOTE_STANDARD) if normalize_ruota(r)]
        max_idx = end_idx if end_idx is not None else len(self.archivio) - 1

        for idx in range(start_idx, max_idx + 1):
            est = self.archivio[idx]

            for i in range(len(target_ruote)):
                r1 = target_ruote[i]
                nums1 = est.get_numeri(r1)
                if len(nums1) < 5:
                    continue

                for j in range(i + 1, len(target_ruote)):
                    r2 = target_ruote[j]
                    nums2 = est.get_numeri(r2)
                    if len(nums2) < 5:
                        continue

                    for p1_a in range(5):
                        for p1_b in range(p1_a + 1, 5):
                            a, b = nums1[p1_a], nums1[p1_b]
                            d_ab = distanza_ciclometrica(a, b)

                            for p2_c in range(5):
                                for p2_d in range(p2_c + 1, 5):
                                    if isotopia and (p1_a != p2_c or p1_b != p2_d):
                                        continue

                                    c, d = nums2[p2_c], nums2[p2_d]
                                    d_cd = distanza_ciclometrica(c, d)

                                    if d_ab != d_cd or d_ab == 0:
                                        continue

                                    # Verifica distanze incrociate o laterali
                                    d_ac = distanza_ciclometrica(a, c)
                                    d_bd = distanza_ciclometrica(b, d)
                                    d_ad = distanza_ciclometrica(a, d)
                                    d_bc = distanza_ciclometrica(b, c)

                                    is_rettangolo = False
                                    is_quadrato = False

                                    # Configurazione 1: lati orizzontali AB e CD, lati verticali AC e BD
                                    if d_ac == d_bd and d_ac > 0:
                                        if d_ab == d_ac:
                                            is_quadrato = True
                                        else:
                                            is_rettangolo = True
                                    # Configurazione 2: diagonali scambiate AD e BC
                                    elif d_ad == d_bc and d_ad > 0:
                                        if d_ab == d_ad:
                                            is_quadrato = True
                                        else:
                                            is_rettangolo = True

                                    # Verifica anche armonia delle somme ciclometriche diagonali
                                    # In spaziometria: A + D == B + C (mod 90)
                                    somma_diag1 = somma_ciclometrica(a, d)
                                    somma_diag2 = somma_ciclometrica(b, c)
                                    if somma_diag1 == somma_diag2:
                                        is_rettangolo = True

                                    match = False
                                    nome_tipo = ""
                                    if is_quadrato and tipo_figura in ("Tutti", "Quadrato"):
                                        match = True
                                        nome_tipo = "Quadrato Ciclometrico"
                                    elif is_rettangolo and not is_quadrato and tipo_figura in ("Tutti", "Rettangolo"):
                                        match = True
                                        nome_tipo = "Rettangolo Ciclometrico"

                                    if match:
                                        # Calcolo chiusura: punto centrale, somma comune o diametrale
                                        centro = punti_medi_ciclometrici(a, d)[0]
                                        somma_com = somma_diag1
                                        chiusure = [centro, diametrale(centro), somma_com]
                                        # Elimina duplicati preservando ordine
                                        chiusure_uniche: List[int] = []
                                        for ch in chiusure:
                                            if ch not in chiusure_uniche:
                                                chiusure_uniche.append(ch)

                                        segnale = SegnaleCiclometrico(
                                            tipo=nome_tipo,
                                            id_concorso=est.id_concorso,
                                            data=est.data,
                                            ruote=[r1, r2],
                                            estratti_dettaglio=[
                                                (r1, p1_a + 1, a),
                                                (r1, p1_b + 1, b),
                                                (r2, p2_c + 1, c),
                                                (r2, p2_d + 1, d)
                                            ],
                                            numeri=[a, b, c, d],
                                            distanze=[d_ab, d_cd, d_ac, d_bd],
                                            chiusure=chiusure_uniche[:2],
                                            dettaglio=f"{nome_tipo} tra {r1}({a},{b}) e {r2}({c},{d}) - Lati: {d_ab}, {d_ac}"
                                        )

                                        if colpi_verifica > 0:
                                            self._verifica_esito(segnale, idx, colpi_verifica)

                                        risultati.append(segnale)

        return risultati

    def cerca_simmetrie(
        self,
        ruote: Optional[List[str]] = None,
        start_idx: int = 0,
        end_idx: Optional[int] = None,
        colpi_verifica: int = 9
    ) -> List[SegnaleCiclometrico]:
        """
        Cerca configurazioni a simmetria diametrale o assiale:
        due coppie di estratti su ruote diverse con lo stesso asse ciclometrico di simmetria (stessi punti medi).
        """
        risultati: List[SegnaleCiclometrico] = []
        target_ruote = [normalize_ruota(r) for r in (ruote or RUOTE_STANDARD) if normalize_ruota(r)]
        max_idx = end_idx if end_idx is not None else len(self.archivio) - 1

        for idx in range(start_idx, max_idx + 1):
            est = self.archivio[idx]

            for i in range(len(target_ruote)):
                r1 = target_ruote[i]
                nums1 = est.get_numeri(r1)
                if len(nums1) < 5:
                    continue

                for j in range(i + 1, len(target_ruote)):
                    r2 = target_ruote[j]
                    nums2 = est.get_numeri(r2)
                    if len(nums2) < 5:
                        continue

                    for p1_a in range(5):
                        for p1_b in range(p1_a + 1, 5):
                            a, b = nums1[p1_a], nums1[p1_b]
                            m1_a, m1_b = punti_medi_ciclometrici(a, b)

                            for p2_c in range(5):
                                for p2_d in range(p2_c + 1, 5):
                                    c, d = nums2[p2_c], nums2[p2_d]
                                    m2_a, m2_b = punti_medi_ciclometrici(c, d)

                                    # Stesso asse se condividono uno dei due punti medi diametrali
                                    if (m1_a in (m2_a, m2_b)) or (m1_b in (m2_a, m2_b)):
                                        asse = m1_a
                                        chiusure = [asse, diametrale(asse)]

                                        segnale = SegnaleCiclometrico(
                                            tipo="Simmetria Ciclometrica",
                                            id_concorso=est.id_concorso,
                                            data=est.data,
                                            ruote=[r1, r2],
                                            estratti_dettaglio=[
                                                (r1, p1_a + 1, a),
                                                (r1, p1_b + 1, b),
                                                (r2, p2_c + 1, c),
                                                (r2, p2_d + 1, d)
                                            ],
                                            numeri=[a, b, c, d],
                                            distanze=[distanza_ciclometrica(a, b), distanza_ciclometrica(c, d)],
                                            chiusure=chiusure,
                                            dettaglio=f"Simmetria Asse {asse}/{diametrale(asse)}: {r1}({a},{b}) e {r2}({c},{d})"
                                        )

                                        if colpi_verifica > 0:
                                            self._verifica_esito(segnale, idx, colpi_verifica)

                                        risultati.append(segnale)

        return risultati

    def cerca_trapezi(
        self,
        tolleranza_distanza: int = 1,
        ruote: Optional[List[str]] = None,
        start_idx: int = 0,
        end_idx: Optional[int] = None,
        colpi_verifica: int = 9
    ) -> List[SegnaleCiclometrico]:
        """
        Cerca trapezi ciclometrici: due basi AB e CD parallele (stesso asse di simmetria),
        ma con distanze/lunghezze di corda differenti (|d1 - d2| >= 1).
        """
        risultati: List[SegnaleCiclometrico] = []
        target_ruote = [normalize_ruota(r) for r in (ruote or RUOTE_STANDARD) if normalize_ruota(r)]
        max_idx = end_idx if end_idx is not None else len(self.archivio) - 1

        for idx in range(start_idx, max_idx + 1):
            est = self.archivio[idx]

            for i in range(len(target_ruote)):
                r1 = target_ruote[i]
                nums1 = est.get_numeri(r1)
                if len(nums1) < 5:
                    continue

                for j in range(i + 1, len(target_ruote)):
                    r2 = target_ruote[j]
                    nums2 = est.get_numeri(r2)
                    if len(nums2) < 5:
                        continue

                    for p1_a in range(5):
                        for p1_b in range(p1_a + 1, 5):
                            a, b = nums1[p1_a], nums1[p1_b]
                            d_ab = distanza_ciclometrica(a, b)
                            m1_a, m1_b = punti_medi_ciclometrici(a, b)

                            for p2_c in range(5):
                                for p2_d in range(p2_c + 1, 5):
                                    c, d = nums2[p2_c], nums2[p2_d]
                                    d_cd = distanza_ciclometrica(c, d)
                                    m2_a, m2_b = punti_medi_ciclometrici(c, d)

                                    # Basi differenti
                                    if d_ab != d_cd and d_ab > 0 and d_cd > 0:
                                        # Parallele: condividono l'asse di simmetria (o entro tolleranza angolare)
                                        diff_asse = min(
                                            distanza_ciclometrica(m1_a, m2_a),
                                            distanza_ciclometrica(m1_a, m2_b)
                                        )

                                        if diff_asse <= tolleranza_distanza:
                                            # Calcolo chiusura armonica
                                            chiusura = fuori90(somma_ciclometrica(a, b) - c)
                                            chiusure = [chiusura, diametrale(chiusura)]

                                            segnale = SegnaleCiclometrico(
                                                tipo="Trapezio Ciclometrico",
                                                id_concorso=est.id_concorso,
                                                data=est.data,
                                                ruote=[r1, r2],
                                                estratti_dettaglio=[
                                                    (r1, p1_a + 1, a),
                                                    (r1, p1_b + 1, b),
                                                    (r2, p2_c + 1, c),
                                                    (r2, p2_d + 1, d)
                                                ],
                                                numeri=[a, b, c, d],
                                                distanze=[d_ab, d_cd],
                                                chiusure=chiusure,
                                                dettaglio=f"Trapezio Ciclometrico: basi {d_ab} su {r1} e {d_cd} su {r2}"
                                            )

                                            if colpi_verifica > 0:
                                                self._verifica_esito(segnale, idx, colpi_verifica)

                                            risultati.append(segnale)

        return risultati

    def _verifica_esito(self, segnale: SegnaleCiclometrico, est_idx: int, k_colpi: int):
        """
        Verifica se i numeri di chiusura/previsione sono sortiti nelle k estrazioni successive
        sulle ruote della struttura.
        """
        subseq = self.archivio.get_subsequent_extractions(est_idx, k_colpi)
        if not subseq:
            segnale.esito = EsitoColpo(positivo=False, tipo_sortita="In corso / dati futuri assenti")
            return

        target_nums = set(segnale.chiusure)

        for colpo_num, est in enumerate(subseq, 1):
            for r in segnale.ruote:
                estratti_ruota = set(est.get_numeri(r))
                presi = target_nums.intersection(estratti_ruota)
                if len(presi) >= 2:
                    segnale.esito = EsitoColpo(
                        positivo=True,
                        colpo=colpo_num,
                        data_esito=est.data,
                        ruota_esito=r,
                        numeri_usciti=sorted(list(presi)),
                        tipo_sortita="Ambo"
                    )
                    return
                elif len(presi) == 1:
                    segnale.esito = EsitoColpo(
                        positivo=True,
                        colpo=colpo_num,
                        data_esito=est.data,
                        ruota_esito=r,
                        numeri_usciti=sorted(list(presi)),
                        tipo_sortita="Ambata"
                    )
                    return

        segnale.esito = EsitoColpo(
            positivo=False,
            colpo=None,
            tipo_sortita="Negativo"
        )
