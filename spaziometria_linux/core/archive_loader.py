"""
core/archive_loader.py
Parser universale e robusto per archivi storici del Lotto (CSV, TXT, TSV).
Supporta layout estesi (tutte le ruote su una riga) e compatti (una riga per ruota),
con normalizzazione delle date, validazione 1..90 e gestione tollerante degli errori.
"""

import os
import re
from datetime import datetime, date
from typing import List, Dict, Tuple, Optional, Any
from .models import Estrazione, ArchivioLotto, RUOTE_STANDARD, normalize_ruota


DATE_PATTERNS = [
    r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})",  # YYYY-MM-DD
    r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})",  # DD/MM/YYYY o DD-MM-YYYY
]


MESI_ITALIANI = {
    "gennaio": 1, "gen": 1,
    "febbraio": 2, "feb": 2,
    "marzo": 3, "mar": 3,
    "aprile": 4, "apr": 4,
    "maggio": 5, "mag": 5,
    "giugno": 6, "giu": 6,
    "luglio": 7, "lug": 7,
    "agosto": 8, "ago": 8,
    "settembre": 9, "set": 9,
    "ottobre": 10, "ott": 10,
    "novembre": 11, "nov": 11,
    "dicembre": 12, "dic": 12
}


# Se True la fonte in lettura usa l'ordine "non standard" (mese/giorno invertiti).
_INVERTI_DATE = False


def _mk(y: int, m: int, d: int) -> Optional[date]:
    try:
        return date(y, m, d)
    except ValueError:
        return None


def _candidati_numerici(d_clean: str):
    """(data_standard, data_scambiata) per formati numerici; None se il formato è un altro.
    gg/mm/aaaa -> scambiata mm/gg/aaaa ;  aaaa-mm-gg -> scambiata aaaa-gg-mm."""
    m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})$", d_clean)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return _mk(y, b, a), _mk(y, a, b)
    m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$", d_clean)
    if m:
        y, a, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return _mk(y, a, b), _mk(y, b, a)
    return None


def rileva_inversione_date(testo: str) -> bool:
    """True se nel testo prevalgono date che hanno senso SOLO con giorno e mese invertiti
    (es. 11/25/2026). Le date ambigue (es. 05/11/2026) non votano."""
    standard = scambiate = 0
    for m in re.finditer(r"(?<![\d/.\-])\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}(?![\d/.\-])", testo):
        c = _candidati_numerici(m.group(0))
        if not c:
            continue
        std, sw = c
        if std and not sw:
            standard += 1
        elif sw and not std:
            scambiate += 1
    return scambiate > standard


def parse_date_flexible(d_str: str) -> Optional[date]:
    """Interpreta una data in vari formati (numerici e con nome del mese).
    Le date numeriche con giorno/mese invertiti vengono sistemate invece di essere scartate:
    se solo una lettura è valida (es. 11/25/2026) si usa quella; se entrambe lo sono
    decide l'ordine rilevato per la fonte in lettura."""
    d_clean = d_str.strip()
    cand = _candidati_numerici(d_clean)
    if cand:
        std, sw = cand
        for c in ((sw, std) if _INVERTI_DATE else (std, sw)):
            if c:
                return c
        return None

    # Formato con mese esteso italiano: es. "20 Novembre 2026" o "5 Gen 2023"
    m_testo = re.search(r"(\d{1,2})\s+([a-zA-Zàèéìòù]+)\.?\s+(\d{4})", d_clean, re.IGNORECASE)
    if m_testo:
        try:
            day = int(m_testo.group(1))
            m_nome = m_testo.group(2).lower()
            year = int(m_testo.group(3))
            if m_nome in MESI_ITALIANI:
                return date(year, MESI_ITALIANI[m_nome], day)
        except ValueError:
            pass

    return None


class ArchiveParseReport:
    """Riepilogo dell'operazione di caricamento archivio."""
    def __init__(self):
        self.righe_totali: int = 0
        self.estrazioni_caricate: int = 0
        self.righe_ignorate: int = 0
        self.duplicati_trovati: int = 0
        self.avvisi: List[str] = []

    @property
    def has_warnings(self) -> bool:
        return len(self.avvisi) > 0


class ArchiveLoader:
    """
    Caricatore di archivi del Lotto con riconoscimento automatico di separatori e formati.
    """

    @staticmethod
    def load_from_file(filepath: str) -> Tuple[ArchivioLotto, ArchiveParseReport]:
        report = ArchiveParseReport()
        if not os.path.exists(filepath):
            report.avvisi.append(f"File non trovato: {filepath}")
            return ArchivioLotto([]), report

        try:
            with open(filepath, "r", encoding="utf-8-sig", errors="replace") as f:
                lines = f.readlines()
        except Exception as e:
            report.avvisi.append(f"Errore lettura file: {str(e)}")
            return ArchivioLotto([]), report

        report.righe_totali = len(lines)
        if not lines:
            report.avvisi.append("Il file è vuoto.")
            return ArchivioLotto([]), report

        # Rileva formato esaminando le prime righe utili
        estrazioni = ArchiveLoader._parse_lines(lines, report)

        # Gestione duplicati per data / id_concorso
        unique_map: Dict[Tuple[date, int], Estrazione] = {}
        for est in estrazioni:
            key = (est.data, est.id_concorso)
            if key in unique_map:
                report.duplicati_trovati += 1
                # Aggiorna ruote se l'estrazione precedente era parziale
                existing = unique_map[key]
                for r, nums in est.ruote.items():
                    if r not in existing.ruote:
                        existing.ruote[r] = nums
            else:
                unique_map[key] = est

        final_estrazioni = list(unique_map.values())
        report.estrazioni_caricate = len(final_estrazioni)

        archivio = ArchivioLotto(final_estrazioni)
        return archivio, report

    @staticmethod
    def _html_a_righe(html_content: str) -> List[str]:
        """Converte l'HTML in righe di testo: una riga per <tr>/blocco, celle separate da ';'."""
        import html as html_lib
        t = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", html_content)
        t = re.sub(r"(?i)</t[dh]\s*>", ";", t)
        t = re.sub(r"(?i)<br\s*/?>|</(?:tr|p|div|li|h[1-6]|table|section|article|ul|ol|thead|tbody)\s*>", "\n", t)
        t = re.sub(r"<[^>]+>", " ", t)
        t = html_lib.unescape(t)
        righe = []
        for riga in t.splitlines():
            riga = re.sub(r"[ \t\xa0]+", " ", riga).strip()
            riga = re.sub(r"\s*:\s*(?=;|$)", "", riga)
            riga = re.sub(r"\s*;\s*", ";", riga).strip("; ")
            if riga:
                righe.append(riga)
        return righe

    @staticmethod
    def _cerca_data_in_riga(riga: str) -> Optional[date]:
        oggi_anno = date.today().year + 1
        for m in re.finditer(r"\d{1,2}[-/.]\d{1,2}[-/.]\d{4}|\d{4}[-/.]\d{1,2}[-/.]\d{1,2}", riga):
            d = parse_date_flexible(m.group(0))
            if d and 1871 <= d.year <= oggi_anno:
                return d
        m = re.search(r"\d{1,2}\s+[A-Za-zàèéìòù]+\.?\s+\d{4}", riga)
        if m:
            d = parse_date_flexible(m.group(0))
            if d and 1871 <= d.year <= oggi_anno:
                return d
        return None

    @staticmethod
    def _parse_blocchi(righe: List[str]) -> List[Estrazione]:
        """Pagine con più estrazioni: una data (titolo o riga) seguita dalle ruote con i 5 numeri."""
        risultati: List[Estrazione] = []
        corrente: Optional[date] = None
        ruote: Dict[str, Tuple[int, ...]] = {}

        def chiudi():
            if corrente and len(ruote) >= 10:
                risultati.append(Estrazione(
                    id_concorso=corrente.year * 1000 + corrente.month * 31 + corrente.day,
                    data=corrente, ruote=dict(ruote)))

        for riga in righe:
            d = ArchiveLoader._cerca_data_in_riga(riga)
            if d:
                chiudi()
                corrente, ruote = d, {}
            if not corrente:
                continue
            ruota_att: Optional[str] = None
            nums: List[int] = []

            def conferma():
                if ruota_att and len(nums) == 5 and ruota_att not in ruote:
                    ruote[ruota_att] = tuple(nums)

            for tok in (t for t in re.split(r"[;|\s:,]+", riga) if t):
                if tok.isdigit():
                    if ruota_att and 1 <= int(tok) <= 90 and len(nums) < 5:
                        nums.append(int(tok))
                    continue
                r = normalize_ruota(tok)
                if r:
                    conferma()
                    ruota_att, nums = r, []
            conferma()
        chiudi()
        return risultati

    @staticmethod
    def _parse_tabella_intestata(righe: List[str]) -> List[Estrazione]:
        """Tabelle con le ruote nell'intestazione (es. archivio annuale di Xamig):
        CONCORSO;DATA;Bari;Cagliari;...  e righe  188;24/11/2026;75 76 71 83 43;61 49 ...
        I 5 numeri di ogni ruota stanno nella stessa cella."""
        risultati: List[Estrazione] = []
        colonne: Optional[List[Optional[str]]] = None
        idx_data_intest: Optional[int] = None
        for riga in righe:
            celle = [c.strip() for c in riga.split(";")]
            mappa = [normalize_ruota(c) if c and not c[0].isdigit() and len(c) <= 20 else None
                     for c in celle]
            sigle = {m for m in mappa if m and m != "TUTTE"}
            if len(sigle) >= 10:
                colonne = mappa
                idx_data_intest = next((k for k, c in enumerate(celle)
                                        if c.strip().upper() in ("DATA", "DATE")), None)
                continue
            if not colonne:
                continue
            data = None
            for c in celle:
                data = ArchiveLoader._cerca_data_in_riga(c)
                if data:
                    break
            if not data:
                continue
            # allineamento: la colonna DATA dell'intestazione deve coincidere con la cella-data
            # della riga (regge celle extra all'inizio o in fondo alla riga)
            idx_data_riga = next((k for k, c in enumerate(celle)
                                  if ArchiveLoader._cerca_data_in_riga(c)), None)
            if idx_data_riga is None:
                continue
            scarto = idx_data_riga - idx_data_intest if idx_data_intest is not None else len(celle) - len(colonne)
            if scarto < 0 or any(i + scarto >= len(celle) for i, sg in enumerate(colonne) if sg):
                continue
            ruote: Dict[str, Tuple[int, ...]] = {}
            for i, sigla in enumerate(colonne):
                if not sigla or sigla == "TUTTE" or sigla in ruote:
                    continue
                nums = [int(x) for x in re.findall(r"\d{1,2}", celle[i + scarto])]
                if len(nums) == 5 and all(1 <= n <= 90 for n in nums):
                    ruote[sigla] = tuple(nums)
            if len(ruote) >= 10:
                risultati.append(Estrazione(
                    id_concorso=data.year * 1000 + data.month * 31 + data.day,
                    data=data, ruote=ruote))
        return risultati

    @staticmethod
    def _parse_flusso_numeri(righe: List[str]) -> List[Estrazione]:
        """Indipendente dalla struttura HTML: ogni data seguita da 55 numeri (1..90) consecutivi
        è un'estrazione completa (11 ruote x 5 numeri). L'ordine delle ruote è quello
        dell'intestazione più vicina sopra la prima riga (altrimenti ordine alfabetico + Nazionale)."""
        tok = [t for t in re.split(r"[\s;|,]+", "\n".join(righe)) if t]
        re_data = re.compile(r"^(?:\d{1,2}[/.\-]\d{1,2}[/.\-]\d{4}|\d{4}-\d{1,2}-\d{1,2})$")
        anno_max = date.today().year + 1
        trovate: List[Tuple[int, date, List[int]]] = []
        visti = set()
        n = len(tok)
        for i, t in enumerate(tok):
            if not re_data.match(t):
                continue
            d = parse_date_flexible(t)
            if not d or not (1871 <= d.year <= anno_max) or d in visti:
                continue
            j, saltati = i + 1, 0
            while j < n and saltati < 3 and not tok[j].isdigit() and not re_data.match(tok[j]):
                j += 1
                saltati += 1
            nums: List[int] = []
            while j < n and len(nums) < 55 and tok[j].isdigit() and 1 <= int(tok[j]) <= 90:
                nums.append(int(tok[j]))
                j += 1
            if len(nums) == 55:
                visti.add(d)
                trovate.append((i, d, nums))
        if not trovate:
            return []

        ordine = ["BA", "CA", "FI", "GE", "MI", "NA", "PA", "RM", "TO", "VE", "NZ"]
        prima = trovate[0][0]
        # Nomi di ruota negli ultimi 40 elementi prima della prima riga di dati: gli ultimi 11
        # (distinti) sono l'intestazione della tabella, anche con simboli/frecce in mezzo.
        # Un eventuale elenco "Ruote del Lotto" più in alto, in altro ordine, viene ignorato.
        vicini = [normalize_ruota(x) for x in tok[max(0, prima - 40):prima] if not x[0].isdigit()]
        vicini = [v for v in vicini if v and v != "TUTTE"]
        if len(vicini) >= 11 and len(set(vicini[-11:])) == 11:
            ordine = vicini[-11:]

        risultati = []
        for _, d, nums in trovate:
            ruote = {sg: tuple(nums[q * 5:(q + 1) * 5]) for q, sg in enumerate(ordine)}
            risultati.append(Estrazione(
                id_concorso=d.year * 1000 + d.month * 31 + d.day, data=d, ruote=ruote))
        return risultati

    @staticmethod
    def _diagnostica_pagina(righe: List[str]) -> str:
        """Riassunto breve del testo della pagina, utile quando non si riconosce nulla."""
        tok = [t for t in re.split(r"[\s;|,]+", "\n".join(righe)) if t]
        re_data = re.compile(r"^\d{1,2}[/.\-]\d{1,2}[/.\-]\d{4}$")
        idx = [i for i, t in enumerate(tok) if re_data.match(t)]
        if not idx:
            return f"Diagnostica pagina: {len(tok)} elementi di testo, nessuna data gg/mm/aaaa trovata."
        i = idx[min(1, len(idx) - 1)]
        brano = " ".join(tok[max(0, i - 3): i + 14])
        return f"Diagnostica pagina: {len(idx)} date trovate. Esempio di testo: «{brano}»"

    @staticmethod
    def _parse_html_multi(html_content: str, report: Optional["ArchiveParseReport"] = None) -> List[Estrazione]:
        """Legge pagine HTML che contengono PIÙ estrazioni (anche un anno intero).
        Prova i lettori disponibili e tiene il migliore.
        Ritorna [] se la pagina contiene meno di 2 estrazioni (si usa allora il lettore singolo)."""
        righe = ArchiveLoader._html_a_righe(html_content)
        lettori = [
            lambda: ArchiveLoader._parse_lines_core(righe, ArchiveParseReport()),
            lambda: ArchiveLoader._parse_blocchi(righe),
            lambda: ArchiveLoader._parse_tabella_intestata(righe),
            lambda: ArchiveLoader._parse_flusso_numeri(righe),
        ]
        candidati: List[List[Estrazione]] = []
        for lettore in lettori:
            try:
                candidati.append(lettore())
            except Exception:
                pass
        migliore = max(candidati, key=len) if candidati else []
        if len(migliore) >= 2:
            return migliore
        if report is not None and len(html_content) > 20000:
            report.avvisi.append(ArchiveLoader._diagnostica_pagina(righe))
        return []

    @staticmethod
    def _parse_html_page(html_content: str, report: ArchiveParseReport) -> List[Estrazione]:
        """
        Parser specializzato per estrarre le estrazioni del Lotto da pagine HTML
        (LottoCED, Xamig, Estrazionedellotto, Lottomatica, ecc.).
        Supporta sia layout a tabelle classiche <table> che moderni contenitori <div>/flex.
        """
        import html as html_lib
        text_clean = html_lib.unescape(html_content)

        # Pagine con più estrazioni (storico di mesi/anni): lettura a blocchi
        multi = ArchiveLoader._parse_html_multi(html_content, report)
        if multi:
            return multi

        # Cerca la data principale nella pagina
        data_trovata: Optional[date] = None
        # Pattern per data es. "19/11/2026", "2026-11-19" o "19 Novembre 2026"
        m_date = re.search(r"(?:estrazione|data|del)\s*(?:di|del)?\s*[:\s]*(\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{4}[/-]\d{1,2}[/-]\d{1,2}|\d{1,2}\s+[a-zA-Zàèéìòù]+\s+\d{4})", text_clean, re.IGNORECASE)
        if m_date:
            data_trovata = parse_date_flexible(m_date.group(1))

        if not data_trovata:
            # Cerca qualsiasi data valida nel testo
            for tok_match in re.finditer(r"(\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{1,2}\s+[a-zA-Zàèéìòù]+\s+\d{4})", text_clean):
                d_c = parse_date_flexible(tok_match.group(1))
                if d_c and (1871 <= d_c.year <= date.today().year + 1):
                    data_trovata = d_c
                    break

        if not data_trovata:
            report.avvisi.append("Parsing HTML: data dell'estrazione non trovata, pagina scartata.")
            return []

        # Cerca numero concorso
        concorso_val: Optional[int] = None
        m_conc = re.search(r"concorso\s*(?:n\.?|numero)?\s*(\d+)", text_clean, re.IGNORECASE)
        if m_conc:
            try:
                concorso_val = int(m_conc.group(1))
            except ValueError:
                pass

        if concorso_val is None:
            concorso_val = data_trovata.year * 1000 + data_trovata.month * 31 + data_trovata.day

        # Estrazione delle ruote e dei relativi 5 numeri
        ruote_dict: Dict[str, Tuple[int, int, int, int, int]] = {}

        # Metodo 1: Cerca per righe <tr>...</tr> delle tabelle HTML
        tr_blocks = re.findall(r"<tr[\s\S]*?</tr>", text_clean, re.IGNORECASE)
        for tr in tr_blocks:
            tr_text = re.sub(r"<[^>]+>", " ", tr).strip()
            tokens = [t.strip().upper() for t in tr_text.split() if t.strip()]
            if not tokens:
                continue

            r_found = None
            for tok in tokens[:3]:
                r_norm = normalize_ruota(tok)
                if r_norm:
                    r_found = r_norm
                    break

            if r_found:
                raw_nums = [int(n) for n in re.findall(r"\b\d{1,2}\b", tr_text) if 1 <= int(n) <= 90]
                if len(raw_nums) >= 5:
                    ruote_dict[r_found] = tuple(raw_nums[:5])

        # Metodo 2: Se Metodo 1 ha trovato meno di 10 ruote, esegui scansione a blocchi per ruota
        if len(ruote_dict) < 10:
            for r_sigla, r_nome in [("BA", "BARI"), ("CA", "CAGLIARI"), ("FI", "FIRENZE"),
                                     ("GE", "GENOVA"), ("MI", "MILANO"), ("NA", "NAPOLI"),
                                     ("PA", "PALERMO"), ("RM", "ROMA"), ("TO", "TORINO"),
                                     ("VE", "VENEZIA"), ("NZ", "NAZIONALE")]:
                if r_sigla in ruote_dict:
                    continue

                # Cerca il nome della ruota (parola intera) e leggi i numeri che seguono,
                # fermandosi alla ruota successiva o dopo 350 caratteri
                for m_ruota in re.finditer(rf"\b(?:{r_nome}|{r_sigla})\b", text_clean, re.IGNORECASE):
                    snippet = text_clean[m_ruota.end(): m_ruota.end() + 350]
                    m_next = re.search(
                        r"\b(?:BARI|CAGLIARI|FIRENZE|GENOVA|MILANO|NAPOLI|PALERMO|ROMA|TORINO|VENEZIA|NAZIONALE)\b",
                        snippet, re.IGNORECASE)
                    if m_next:
                        snippet = snippet[:m_next.start()]
                    snippet_txt = re.sub(r"<[^>]+>", " ", snippet)
                    nums = [int(x) for x in re.findall(r"\b\d{1,2}\b", snippet_txt) if 1 <= int(x) <= 90]
                    if len(nums) >= 5:
                        ruote_dict[r_sigla] = tuple(nums[:5])
                        break

        if len(ruote_dict) >= 10:
            est = Estrazione(id_concorso=concorso_val, data=data_trovata, ruote=ruote_dict)
            return [est]
        else:
            report.avvisi.append(f"Parsing HTML: trovate solo {len(ruote_dict)} ruote valide su 11.")
            return []

    @staticmethod
    def _parse_lines(lines: List[str], report: ArchiveParseReport) -> List[Estrazione]:
        """Rileva l'ordine delle date della fonte, poi interpreta le righe."""
        global _INVERTI_DATE
        precedente = _INVERTI_DATE
        try:
            _INVERTI_DATE = rileva_inversione_date("\n".join(lines))
            if _INVERTI_DATE:
                report.avvisi.append("Date con mese/giorno invertiti rilevate: ordine corretto automaticamente.")
            return ArchiveLoader._parse_lines_core(lines, report)
        finally:
            _INVERTI_DATE = precedente

    @staticmethod
    def _parse_lines_core(lines: List[str], report: ArchiveParseReport) -> List[Estrazione]:
        # Filtra righe di commento o vuote
        content_lines = []
        for idx, line in enumerate(lines, 1):
            s = line.strip()
            if not s or s.startswith("#") or s.startswith("//"):
                continue
            content_lines.append((idx, s))

        if not content_lines:
            return []

        # Verifica se il contenuto è una pagina HTML (es. da LottoCED, Xaming, Estrazionedellotto)
        blob_testo = "\n".join(s for _, s in content_lines[:40])
        if "<html" in blob_testo.lower() or "<table" in blob_testo.lower() or "<body" in blob_testo.lower() or "<tr" in blob_testo.lower():
            html_full = "\n".join(s for _, s in content_lines)
            return ArchiveLoader._parse_html_page(html_full, report)

        # Determina separatore dominante
        first_sample = [s for _, s in content_lines[:15]]
        sample_blob = "\n".join(first_sample)
        sep_counts = {
            ";": sample_blob.count(";"),
            ",": sample_blob.count(","),
            "\t": sample_blob.count("\t"),
            "|": sample_blob.count("|")
        }
        best_sep = max(sep_counts, key=sep_counts.get)
        if sep_counts[best_sep] < 5:
            # Forse separato da spazi/tab
            best_sep = None

        # Controlla se la prima riga è un header testuale
        first_idx, first_line = content_lines[0]
        header_tokens = [t.strip().upper() for t in (first_line.split(best_sep) if best_sep else first_line.split())]
        has_header = any(h in ["DATA", "DATE", "CONCORSO", "RUOTA", "BA", "BARI", "E1"] for h in header_tokens)

        data_rows = content_lines[1:] if has_header else content_lines

        # Proviamo a capire se è formato 'Tall' (una riga per ruota) o 'Wide' (tutte le ruote su una riga)
        # Verifichiamo se ci sono nomi di ruote nei primi token
        sample_tokens = [t.strip() for t in (data_rows[0][1].split(best_sep) if best_sep else data_rows[0][1].split())]
        is_tall = any(normalize_ruota(t) is not None for t in sample_tokens[:4])

        if is_tall:
            return ArchiveLoader._parse_tall_format(data_rows, best_sep, report)
        else:
            return ArchiveLoader._parse_wide_or_classic(data_rows, best_sep, header_tokens if has_header else None, report)

    @staticmethod
    def _parse_tall_format(
        rows: List[Tuple[int, str]],
        sep: Optional[str],
        report: ArchiveParseReport
    ) -> List[Estrazione]:
        """
        Formato una riga per ruota:
        es. Data;Ruota;N1;N2;N3;N4;N5  oppure Concorso;Data;Ruota;N1;N2;N3;N4;N5
        """
        # Mappa temporanea: (data, id_concorso) -> Estrazione
        estrazioni_map: Dict[Tuple[date, int], Estrazione] = {}
        auto_concorso = 1

        for line_num, line in rows:
            tokens = [t.strip() for t in (line.split(sep) if sep else line.split()) if t.strip()]
            if len(tokens) < 7:
                report.righe_ignorate += 1
                report.avvisi.append(f"Riga {line_num}: token insufficienti ({len(tokens)})")
                continue

            # Individua la data
            d: Optional[date] = None
            ruota_str: Optional[str] = None
            concorso_val: Optional[int] = None
            numeri_tokens: List[str] = []

            for token in tokens:
                if d is None:
                    d_parsed = parse_date_flexible(token)
                    if d_parsed:
                        d = d_parsed
                        continue
                if concorso_val is None and token.isdigit() and len(token) >= 4 and int(token) > 1800:
                    # Potrebbe essere concorso o anno
                    concorso_val = int(token)
                    continue
                r_norm = normalize_ruota(token)
                if ruota_str is None and r_norm:
                    ruota_str = r_norm
                    continue
                if token.isdigit():
                    numeri_tokens.append(token)

            if not d:
                report.righe_ignorate += 1
                report.avvisi.append(f"Riga {line_num}: data non valida.")
                continue

            if not ruota_str:
                report.righe_ignorate += 1
                report.avvisi.append(f"Riga {line_num}: ruota non riconosciuta.")
                continue

            if len(numeri_tokens) < 5:
                report.righe_ignorate += 1
                report.avvisi.append(f"Riga {line_num}: trovati solo {len(numeri_tokens)} numeri invece di 5.")
                continue

            try:
                nums = tuple(int(x) for x in numeri_tokens[:5])
                # Validazione 1..90
                if any(n < 1 or n > 90 for n in nums):
                    report.righe_ignorate += 1
                    report.avvisi.append(f"Riga {line_num}: numeri fuori dal range 1..90: {nums}")
                    continue
            except ValueError:
                report.righe_ignorate += 1
                report.avvisi.append(f"Riga {line_num}: errore di conversione numerica.")
                continue

            c_id = concorso_val if concorso_val is not None else (d.year * 1000 + d.month * 31 + d.day)
            key = (d, c_id)
            if key not in estrazioni_map:
                estrazioni_map[key] = Estrazione(id_concorso=c_id, data=d, ruote={})

            estrazioni_map[key].ruote[ruota_str] = nums

        return list(estrazioni_map.values())

    @staticmethod
    def _parse_wide_or_classic(
        rows: List[Tuple[int, str]],
        sep: Optional[str],
        header: Optional[List[str]],
        report: ArchiveParseReport
    ) -> List[Estrazione]:
        """
        Formato esteso: tutte le ruote su una sola riga.
        Es. Concorso;Data;BA1..BA5;CA1..CA5... (fino a 55 o 57 colonne)
        oppure classico Spaziometria: concorso data 1.2.3.4.5 6.7.8.9.10 ...
        """
        estrazioni: List[Estrazione] = []

        for line_num, line in rows:
            # Dividi per separatore se presente, altrimenti per spazi
            if sep:
                tokens = [t.strip() for t in line.split(sep) if t.strip()]
            else:
                tokens = [t.strip() for t in line.split() if t.strip()]

            if len(tokens) < 11:
                # Troppo corta per un'estrazione completa
                report.righe_ignorate += 1
                continue

            d: Optional[date] = None
            concorso: Optional[int] = None
            number_groups: List[Tuple[int, int, int, int, int]] = []
            all_raw_numbers: List[int] = []

            # Ispeziona i token
            idx_start_numbers = 0
            for i, tok in enumerate(tokens[:4]):
                d_cand = parse_date_flexible(tok)
                if d_cand and d is None:
                    d = d_cand
                    idx_start_numbers = max(idx_start_numbers, i + 1)
                    continue
                if tok.isdigit() and concorso is None:
                    concorso = int(tok)
                    idx_start_numbers = max(idx_start_numbers, i + 1)
                    continue

            if d is None:
                # Prova a cercare in tutta la riga un token data
                for i, tok in enumerate(tokens):
                    d_cand = parse_date_flexible(tok)
                    if d_cand:
                        d = d_cand
                        idx_start_numbers = i + 1
                        break

            if d is None:
                report.righe_ignorate += 1
                report.avvisi.append(f"Riga {line_num}: data mancante.")
                continue

            if concorso is None:
                concorso = d.year * 1000 + d.month * 31 + d.day

            # Raccogli numeri rimanenti
            for tok in tokens[idx_start_numbers:]:
                # Potrebbe essere raggruppato con punti o trattini, es. "12.34.56.78.90"
                if "." in tok or "-" in tok:
                    subtoks = re.split(r"[-.]", tok)
                    for st in subtoks:
                        if st.isdigit():
                            all_raw_numbers.append(int(st))
                elif tok.isdigit():
                    all_raw_numbers.append(int(tok))

            # Controlla se abbiamo estratti per 10 o 11 ruote (50 o 55 numeri)
            if len(all_raw_numbers) < 50:
                # Forse una singola ruota o riga parziale
                report.righe_ignorate += 1
                report.avvisi.append(f"Riga {line_num}: numeri insufficienti ({len(all_raw_numbers)}) per formato esteso.")
                continue

            # Mappa i numeri alle ruote standard
            ruote_dict: Dict[str, Tuple[int, int, int, int, int]] = {}
            num_chunks = [all_raw_numbers[i:i+5] for i in range(0, len(all_raw_numbers), 5)]

            for r_idx, chunk in enumerate(num_chunks):
                if r_idx < len(RUOTE_STANDARD) and len(chunk) == 5:
                    r_sigla = RUOTE_STANDARD[r_idx]
                    # Verifica range 1..90
                    valid_chunk = tuple(chunk)
                    if all(1 <= n <= 90 for n in valid_chunk):
                        ruote_dict[r_sigla] = valid_chunk

            if len(ruote_dict) >= 10:  # Almeno le 10 ruote storiche
                est = Estrazione(id_concorso=concorso, data=d, ruote=ruote_dict)
                estrazioni.append(est)
            else:
                report.righe_ignorate += 1
                report.avvisi.append(f"Riga {line_num}: ruote valide insufficienti ({len(ruote_dict)}).")

        return estrazioni

    @staticmethod
    def export_to_csv(archivio: ArchivioLotto, filepath: str) -> bool:
        """Esporta l'archivio in un file CSV strutturato e leggibile."""
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                # Header
                headers = ["Concorso", "Data"]
                for r in RUOTE_STANDARD:
                    for pos in range(1, 6):
                        headers.append(f"{r}_{pos}")
                f.write(";".join(headers) + "\n")

                for est in archivio.estrazioni:
                    row = [str(est.id_concorso), est.data.strftime("%Y-%m-%d")]
                    for r in RUOTE_STANDARD:
                        nums = est.get_numeri(r)
                        if len(nums) == 5:
                            row.extend(str(n) for n in nums)
                        else:
                            row.extend([""] * 5)
                    f.write(";".join(row) + "\n")
            return True
        except Exception:
            return False
