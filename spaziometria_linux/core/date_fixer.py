"""
core/date_fixer.py
Controllo e correzione delle date delle estrazioni scaricate online.

Non scarta nulla: prova a SISTEMARE le date sospette (giorno/mese invertiti)
usando due prove indipendenti dalla fonte:
  1) CONTENUTO: se i numeri di un'estrazione coincidono con quelli già presenti
     nell'archivio locale in un'altra data, la data giusta è quella dell'archivio.
  2) PLAUSIBILITÀ: una data nel futuro, o in un giorno in cui non si estrae
     (i giorni di estrazione si ricavano dall'archivio stesso), viene riprovata
     con giorno e mese scambiati.
  3) COLLISIONE: se la data dichiarata esiste già in archivio con numeri diversi
     e la data scambiata è plausibile e ancora libera, la data è quasi certamente invertita.
"""
from collections import Counter, defaultdict
from datetime import date, timedelta
from typing import List, Optional, Set


def _id_sintetico(d: date) -> int:
    return d.year * 1000 + d.month * 31 + d.day


def _scambia(d: date) -> Optional[date]:
    try:
        return date(d.year, d.day, d.month)
    except ValueError:
        return None


class DateFixer:
    FINESTRA_GIORNI = 800   # periodo recente usato per capire i giorni di estrazione
    MIN_RUOTE_UGUALI = 3    # ruote con numeri identici per considerare provata una data

    @staticmethod
    def _plausibile(d: date, oggi: date, giorni_validi: Set[int]) -> bool:
        if d > oggi:
            return False
        if d < oggi - timedelta(days=DateFixer.FINESTRA_GIORNI):
            return True  # troppo vecchia per giudicare dal calendario attuale
        return d.weekday() in giorni_validi

    @staticmethod
    def correggi(nuove: List, archivio, log: List[str], oggi: Optional[date] = None) -> List:
        """Corregge in place le date delle estrazioni 'nuove'. Ritorna la stessa lista."""
        if not nuove:
            return nuove
        oggi = oggi or date.today()

        indice = defaultdict(set)      # (ruota, numeri) -> date in archivio
        per_data = {}                  # data -> estrazione locale
        giorni = Counter()             # giorno della settimana -> estrazioni recenti
        if archivio is not None:
            limite = oggi - timedelta(days=DateFixer.FINESTRA_GIORNI)
            for e in archivio.estrazioni:
                per_data.setdefault(e.data, e)
                for r, nums in e.ruote.items():
                    indice[(r, tuple(nums))].add(e.data)
                if e.data >= limite:
                    giorni[e.data.weekday()] += 1
        validi = {w for w, c in giorni.items() if c >= 20} or {1, 3, 4, 5}

        date_scaricate = {e.data for e in nuove}
        corrette_contenuto = corrette_calendario = corrette_collisione = sospette = 0
        for e in nuove:
            vecchia = e.data

            voti = Counter()
            for r, nums in e.ruote.items():
                for d in indice.get((r, tuple(nums)), ()):
                    voti[d] += 1
            if voti:
                d_best, n = voti.most_common(1)[0]
                if n >= DateFixer.MIN_RUOTE_UGUALI:
                    if d_best != e.data:
                        e.data = d_best
                        corrette_contenuto += 1
                        if e.id_concorso == _id_sintetico(vecchia):
                            e.id_concorso = _id_sintetico(d_best)
                    continue

            alt = _scambia(e.data)
            if DateFixer._plausibile(e.data, oggi, validi):
                # 3) collisione con una data già in archivio, ma con numeri diversi
                locale = per_data.get(e.data)
                if locale is not None and alt and alt != e.data and alt not in per_data \
                        and DateFixer._plausibile(alt, oggi, validi):
                    comuni = [r for r in e.ruote if r in locale.ruote]
                    diverse = sum(1 for r in comuni if tuple(e.ruote[r]) != tuple(locale.ruote[r]))
                    if len(comuni) >= 3 and diverse >= 3:
                        e.data = alt
                        corrette_collisione += 1
                        if e.id_concorso == _id_sintetico(vecchia):
                            e.id_concorso = _id_sintetico(alt)
                continue

            # Data impossibile (futura) oppure in giorno insolito. La correzione per calendario
            # è prudente: la data scambiata non deve esistere già in archivio né nel lotto
            # scaricato, altrimenti si tratta quasi sempre di un'estrazione spostata per
            # festività e la data originale resta.
            futura = e.data > oggi
            libera = alt is not None and alt not in per_data and alt not in date_scaricate
            if alt and DateFixer._plausibile(alt, oggi, validi) and (futura or libera):
                e.data = alt
                corrette_calendario += 1
                if e.id_concorso == _id_sintetico(vecchia):
                    e.id_concorso = _id_sintetico(alt)
            else:
                sospette += 1

        if corrette_contenuto:
            log.append(f"Controllo date: {corrette_contenuto} date corrette confrontando i numeri con l'archivio locale.")
        if corrette_calendario:
            log.append(f"Controllo date: {corrette_calendario} date corrette (giorno/mese invertiti, data impossibile o non di estrazione).")
        if corrette_collisione:
            log.append(f"Controllo date: {corrette_collisione} date corrette perché la data dichiarata esisteva già in archivio con numeri diversi (giorno/mese invertiti).")
        if sospette:
            log.append(f"Controllo date: {sospette} date in giorni insoliti mantenute (possibili estrazioni spostate per festività).")
        return nuove
