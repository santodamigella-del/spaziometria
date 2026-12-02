"""
core/online_updater.py
Modulo per l'aggiornamento online automatico delle estrazioni del Lotto.
Supporta sorgenti web (LottoCED, Xaming/Xamig, Estrazionedellotto), archivi di testo storici
(Silop Spaziometria, Community GitHub), archivi compressi ZIP e modalità Multi-Fonte Auto-Fallback.
"""

import io
import zipfile
import urllib.request
import urllib.error
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import List, Tuple, Optional, Dict
from .date_fixer import DateFixer
from .models import Estrazione, ArchivioLotto, RUOTE_STANDARD, normalize_ruota
from .archive_loader import ArchiveLoader, parse_date_flexible


# Archivio annuale Lotto di Xamig (tabella con CONCORSO, DATA e tutte le ruote).
# NB: l'indirizzo /estrazioni-lotto porta alla pagina generale di tutte le lotterie
# e mostra una sola estrazione: non va usato.
URL_XAMIG_ANNO = f"https://www.xamig.com/lotto/{date.today().year}/estrazioni.php"
_RE_XAMIG_ANNO = re.compile(r"xamig\.com/lotto/(\d{4})/estrazioni\.php$", re.IGNORECASE)
_RE_XAMIG_VECCHIO = re.compile(r"^https?://(www\.)?xamig\.com/(estrazioni-lotto|lotto|lotterie\.php)/?$", re.IGNORECASE)

# Dizionario delle sorgenti configurabili per Spaziometria Linux
FONTI_PREDEFINITE: Dict[str, str] = {
    "🔄 Aggiornamento Automatico Multi-Fonte (Consigliato)": "AUTO_MULTI",
    "LottoCED (Estrazioni Web - lottoced.com)": "https://www.lottoced.com/",
    "Xaming / Xamig (Portale Statistico - xamig.com)": URL_XAMIG_ANNO,
    "Silop Spaziometria (Archivio Televideo TXT - silop.it)": "https://www.silop.it/Archivio(televideo)/Archivio.txt",
    "Community Spaziometria GitHub (Estrazionales Lotto TXT)": "https://raw.githubusercontent.com/Lottopython/exstrazionales/refs/heads/main/Estrazionales%20lotto.txt",
    "Estrazioni del Lotto (estrazionedellotto.it)": "https://www.estrazionedellotto.it/",
    "Archivio Ufficiale ZIP (brightstarlottery.it)": "https://www.brightstarlottery.it/STORICO_ESTRAZIONI_LOTTO/storico.zip",
    "URL Personalizzato...": ""
}

# Sequenza delle sorgenti utilizzate nella modalità Auto-Fallback
SORGENTI_AUTO_FALLBACK = [
    ("Xaming / Xamig (Portale Statistico)", URL_XAMIG_ANNO),
    ("LottoCED (Estrazioni Web)", "https://www.lottoced.com/"),
    ("Silop Spaziometria (Archivio TXT)", "https://www.silop.it/Archivio(televideo)/Archivio.txt"),
    ("Community Spaziometria GitHub", "https://raw.githubusercontent.com/Lottopython/exstrazionales/refs/heads/main/Estrazionales%20lotto.txt"),
    ("Estrazioni del Lotto (Web)", "https://www.estrazionedellotto.it/")
]


@dataclass
class UpdateResult:
    """Riepilogo dell'operazione di aggiornamento online."""
    successo: bool
    nuove_estrazioni: int = 0
    totale_estrazioni: int = 0
    data_piu_recente: Optional[date] = None
    messaggio: str = ""
    fonte_utilizzata: str = ""
    log: List[str] = field(default_factory=list)
    archivio_aggiornato: Optional[ArchivioLotto] = None


class OnlineUpdater:
    """
    Gestore del download, scraping e sincronizzazione incrementale delle estrazioni del Lotto.
    """

    @staticmethod
    def _url_xamig(anno: int, pagina: int = 1) -> str:
        base = f"https://www.xamig.com/lotto/{anno}/estrazioni.php"
        return base if pagina <= 1 else f"{base}?page={pagina}"

    @staticmethod
    def _normalizza_url(url: str) -> str:
        """Gli indirizzi generici di Xamig (pagina di tutte le lotterie) vengono portati
        all'archivio annuale del Lotto, che contiene le estrazioni complete."""
        u = (url or "").strip()
        if _RE_XAMIG_VECCHIO.match(u):
            return URL_XAMIG_ANNO
        return u

    @staticmethod
    def _scarica_e_completa(
        url: str,
        archivio_corrente: Optional[ArchivioLotto],
        timeout: int
    ) -> Tuple[List[str], List[str]]:
        """Scarica la sorgente; per l'archivio annuale di Xamig, se l'archivio locale ha un buco
        più lungo di una pagina (50 estrazioni) o a cavallo d'anno, scarica anche le pagine
        precedenti e le concatena."""
        from .archive_loader import ArchiveParseReport
        lines, logs = OnlineUpdater.scarica_archivio_remoto(url, timeout=timeout)
        m = _RE_XAMIG_ANNO.search(OnlineUpdater._normalizza_url(url))
        if not m or not archivio_corrente or len(archivio_corrente) == 0:
            return lines, logs

        ultima_locale = archivio_corrente[-1].data
        anno = int(m.group(1))

        def piu_vecchia(righe: List[str]):
            try:
                est = ArchiveLoader._parse_lines(righe, ArchiveParseReport())
            except Exception:
                return None
            return min((e.data for e in est), default=None)

        tutte = list(lines)
        coperto_da = piu_vecchia(tutte)
        sequenza = [(anno, p) for p in range(2, 7)] + [(anno - 1, p) for p in range(1, 5)]
        for a, p in sequenza:
            if not coperto_da or coperto_da <= ultima_locale:
                break
            if a < ultima_locale.year:
                break
            url_p = OnlineUpdater._url_xamig(a, p)
            try:
                righe, _ = OnlineUpdater.scarica_archivio_remoto(url_p, timeout=timeout)
            except Exception as e:
                logs.append(f"Xamig: pagina {url_p} non disponibile ({e}).")
                continue
            vecchia = piu_vecchia(righe)
            if vecchia is None or vecchia >= coperto_da:
                continue
            tutte.extend(righe)
            coperto_da = vecchia
            logs.append(f"Xamig: l'archivio locale ha un buco più lungo, scaricata anche {url_p}")
        return tutte, logs

    @staticmethod
    def scarica_archivio_remoto(url: str, timeout: int = 15) -> Tuple[List[str], List[str]]:
        """
        Scarica il contenuto dall'URL specificato gestendo HTTP, HTTPS, codifiche e archivi ZIP.
        """
        logs: List[str] = []
        if not url or not url.strip():
            raise ValueError("URL sorgente non valido o vuoto.")

        url_clean = OnlineUpdater._normalizza_url(url)
        if url_clean != url.strip():
            logs.append(f"Indirizzo generico corretto: {url.strip()} -> {url_clean}")
        logs.append(f"Connessione alla sorgente: {url_clean}")

        # Header avanzati per simulare un browser desktop moderno ed evitare blocchi 403
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,text/plain,text/csv,*/*;q=0.8",
            "Accept-Language": "it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate"
        }

        req = urllib.request.Request(url_clean, headers=headers)

        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                content_type = response.headers.get("Content-Type", "")
                logs.append(f"Risposta HTTP {response.status} (Content-Type: {content_type})")

                raw_bytes = response.read()
                logs.append(f"Scaricati {len(raw_bytes)} byte.")

                # Gestione file ZIP (se header ZIP o magic number PK\x03\x04)
                if raw_bytes.startswith(b"PK\x03\x04") or url_clean.lower().endswith(".zip"):
                    logs.append("Rilevato archivio compresso ZIP. Estrazione in memoria in corso...")
                    try:
                        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as z:
                            # Cerca file .txt o .csv all'interno dello zip
                            nomi_file = z.namelist()
                            logs.append(f"File contenuti nello ZIP: {', '.join(nomi_file[:5])}")
                            file_scelto = None
                            for f in nomi_file:
                                if f.lower().endswith((".txt", ".csv")):
                                    file_scelto = f
                                    break
                            if not file_scelto and nomi_file:
                                file_scelto = nomi_file[0]

                            if file_scelto:
                                logs.append(f"Lettura file estratto: {file_scelto}")
                                raw_bytes = z.read(file_scelto)
                    except Exception as ze:
                        logs.append(f"Avviso estrazione ZIP: {str(ze)}. Si procede con decodifica standard.")

                # Decodifica con fallback su charset multipli
                for encoding in ["utf-8-sig", "utf-8", "latin-1", "iso-8859-1", "cp1252"]:
                    try:
                        text = raw_bytes.decode(encoding)
                        logs.append(f"Decodifica testo completata con successo ({encoding}).")
                        lines = text.splitlines(keepends=False)
                        return lines, logs
                    except UnicodeDecodeError:
                        continue

                # Fallback estremo con rimpiazzo caratteri
                text = raw_bytes.decode("utf-8", errors="replace")
                return text.splitlines(keepends=False), logs

        except urllib.error.HTTPError as e:
            logs.append(f"Errore HTTP {e.code}: {e.reason}")
            raise RuntimeError(f"Errore del server remoto (HTTP {e.code}): {e.reason}")
        except urllib.error.URLError as e:
            logs.append(f"Errore di rete o risoluzione DNS: {str(e.reason)}")
            raise RuntimeError(f"Impossibile raggiungere il server remoto: {str(e.reason)}")
        except Exception as e:
            logs.append(f"Eccezione durante il download: {str(e)}")
            raise RuntimeError(f"Errore di download: {str(e)}")

    @staticmethod
    def esegui_aggiornamento(
        archivio_corrente: Optional[ArchivioLotto],
        url_sorgente: str,
        timeout: int = 15
    ) -> UpdateResult:
        """
        Scarica, analizza e unisce le nuove estrazioni all'archivio corrente.
        Se url_sorgente è 'AUTO_MULTI', esegue la scansione a cascata su tutte le fonti storiche (Silop, LottoCED, Xaming, ecc.).
        """
        # Se è richiesta la modalità automatica multi-fonte
        if url_sorgente == "AUTO_MULTI":
            return OnlineUpdater._esegui_aggiornamento_multi_fonte(archivio_corrente, timeout=timeout)

        log: List[str] = []

        try:
            lines, dl_log = OnlineUpdater._scarica_e_completa(url_sorgente, archivio_corrente, timeout)
            log.extend(dl_log)
        except Exception as e:
            log.append(f"FALLITO: {str(e)}")
            return UpdateResult(
                successo=False,
                messaggio=str(e),
                log=log,
                archivio_aggiornato=archivio_corrente
            )

        if not lines:
            log.append("Il contenuto scaricato non contiene righe utili.")
            return UpdateResult(
                successo=False,
                messaggio="Il contenuto scaricato è vuoto.",
                log=log,
                archivio_aggiornato=archivio_corrente
            )

        # Parsing delle righe scaricate con ArchiveLoader
        from .archive_loader import ArchiveParseReport
        report = ArchiveParseReport()
        estrazioni_scaricate = ArchiveLoader._parse_lines(lines, report)

        log.append(f"Estrazioni interpretate dal contenuto remoto: {len(estrazioni_scaricate)}")
        if report.avvisi:
            log.append(f"Avvisi di parsing: {len(report.avvisi)} segnalazioni.")
        if not estrazioni_scaricate:
            for av in report.avvisi[:3]:
                log.append(av)

        if not estrazioni_scaricate:
            log.append("Nessuna estrazione valida riconosciuta nel contenuto.")
            return UpdateResult(
                successo=False,
                messaggio="Nessuna estrazione valida riconosciuta nella sorgente selezionata.",
                log=log,
                archivio_aggiornato=archivio_corrente
            )

        # Merge con l'archivio locale
        return OnlineUpdater._processa_merge(archivio_corrente, estrazioni_scaricate, url_sorgente, log)

    @staticmethod
    def _esegui_aggiornamento_multi_fonte(
        archivio_corrente: Optional[ArchivioLotto],
        timeout: int = 12
    ) -> UpdateResult:
        """
        Tenta l'aggiornamento scorrendo in sequenza le fonti principali
        (Xaming/Xamig, LottoCED, Silop, GitHub Community, Estrazionedellotto)
        fino a trovarne una funzionante.
        """
        log_complessivo: List[str] = ["Avvio aggiornamento automatico multi-fonte (Auto-Fallback)..."]
        primo_risultato_valido: Optional[UpdateResult] = None

        for nome_fonte, url in SORGENTI_AUTO_FALLBACK:
            log_complessivo.append(f"\n--- Tentativo con sorgente: {nome_fonte} ---")
            try:
                lines, dl_log = OnlineUpdater._scarica_e_completa(url, archivio_corrente, timeout)
                log_complessivo.extend(dl_log)

                from .archive_loader import ArchiveParseReport
                report = ArchiveParseReport()
                estrazioni = ArchiveLoader._parse_lines(lines, report)
                log_complessivo.append(f"Estrazioni estratte con successo: {len(estrazioni)}")
                if not estrazioni:
                    for av in report.avvisi[:3]:
                        log_complessivo.append(av)

                if len(estrazioni) > 0:
                    log_complessivo.append(f"Fonte '{nome_fonte}' operativa e valida!")
                    ultima = max(e.data for e in estrazioni)
                    log_complessivo.append(f"Data più recente nella fonte: {ultima.strftime('%d/%m/%Y')}")
                    res = OnlineUpdater._processa_merge(archivio_corrente, estrazioni, nome_fonte, log_complessivo)
                    res.fonte_utilizzata = nome_fonte
                    if res.nuove_estrazioni > 0:
                        return res
                    # Fonte valida ma senza novità (archivio remoto fermo/vecchio): prova la successiva
                    if primo_risultato_valido is None:
                        primo_risultato_valido = res
                    log_complessivo.append(f"Fonte '{nome_fonte}' non contiene estrazioni nuove. Prossima sorgente...")
                else:
                    log_complessivo.append(f"Fonte '{nome_fonte}' non ha restituito estrazioni interpretabili. Prossima sorgente...")

            except Exception as e:
                log_complessivo.append(f"Fonte '{nome_fonte}' non raggiungibile ({str(e)}). Prossima sorgente...")

        # Nessuna fonte ha portato novità, ma almeno una era valida: archivio già aggiornato
        if primo_risultato_valido is not None:
            primo_risultato_valido.log = log_complessivo
            return primo_risultato_valido

        # Se tutte le fonti hanno fallito
        msg_fallimento = "Tutte le sorgenti online predefinite sono risultate temporaneamente non raggiungibili o protette da proxy/captcha."
        log_complessivo.append(f"\nERRORE: {msg_fallimento}")
        return UpdateResult(
            successo=False,
            messaggio=msg_fallimento,
            log=log_complessivo,
            archivio_aggiornato=archivio_corrente
        )

    @staticmethod
    def _processa_merge(
        archivio_corrente: Optional[ArchivioLotto],
        estrazioni_scaricate: List[Estrazione],
        nome_fonte: str,
        log: List[str]
    ) -> UpdateResult:
        """Esegue il merge delle estrazioni scaricate con l'archivio corrente."""
        # Controllo e correzione delle date prima dell'unione (non scarta nulla)
        estrazioni_scaricate = DateFixer.correggi(estrazioni_scaricate, archivio_corrente, log)

        if not archivio_corrente or len(archivio_corrente) == 0:
            nuovo_archivio = ArchivioLotto(estrazioni_scaricate)
            data_max = nuovo_archivio[-1].data if len(nuovo_archivio) > 0 else None
            msg = f"Archivio inizializzato con {len(nuovo_archivio)} estrazioni scaricate da {nome_fonte}."
            log.append(msg)
            return UpdateResult(
                successo=True,
                nuove_estrazioni=len(nuovo_archivio),
                totale_estrazioni=len(nuovo_archivio),
                data_piu_recente=data_max,
                messaggio=msg,
                fonte_utilizzata=nome_fonte,
                log=log,
                archivio_aggiornato=nuovo_archivio
            )

        archivio_fuso, count_nuove = OnlineUpdater.unisci_estrazioni(archivio_corrente, estrazioni_scaricate)
        data_max = archivio_fuso[-1].data if len(archivio_fuso) > 0 else None

        if count_nuove > 0:
            msg = f"Aggiornamento completato con successo: aggiunte {count_nuove} nuove estrazioni (Totale: {len(archivio_fuso)})."
        else:
            msg = f"L'archivio locale è già aggiornato all'ultima estrazione disponibile ({data_max.strftime('%d/%m/%Y') if data_max else '-'})."

        log.append(msg)
        return UpdateResult(
            successo=True,
            nuove_estrazioni=count_nuove,
            totale_estrazioni=len(archivio_fuso),
            data_piu_recente=data_max,
            messaggio=msg,
            fonte_utilizzata=nome_fonte,
            log=log,
            archivio_aggiornato=archivio_fuso
        )

    @staticmethod
    def unisci_estrazioni(
        archivio_base: ArchivioLotto,
        nuove_estrazioni: List[Estrazione]
    ) -> Tuple[ArchivioLotto, int]:
        """
        Esegue il merge incrementale preservando l'ordine cronologico e ricostruendo gli indici.
        """
        # Il confronto avviene sulla sola DATA: il Lotto ha una sola estrazione per giorno,
        # mentre l'id_concorso cambia da fonte a fonte (numero reale o id sintetico).
        # I dati già presenti nell'archivio locale non vengono mai toccati né scartati.
        esistenti_per_data: Dict[date, Estrazione] = {}
        for est in archivio_base.estrazioni:
            esistenti_per_data.setdefault(est.data, est)

        count_prima = len(archivio_base.estrazioni)
        aggiunte: Dict[date, Estrazione] = {}

        for est_nuova in nuove_estrazioni:
            if est_nuova.data in esistenti_per_data:
                esistente = esistenti_per_data[est_nuova.data]
                for r, nums in est_nuova.ruote.items():
                    if r not in esistente.ruote:
                        esistente.ruote[r] = nums
            elif est_nuova.data not in aggiunte:
                aggiunte[est_nuova.data] = est_nuova

        lista_ordinata = sorted(
            list(archivio_base.estrazioni) + list(aggiunte.values()),
            key=lambda e: (e.data, e.id_concorso)
        )
        nuovo_archivio = ArchivioLotto(lista_ordinata)
        return nuovo_archivio, len(aggiunte)

