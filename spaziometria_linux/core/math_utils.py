"""
core/math_utils.py
Fondamenti Matematici del 90 per Spaziometria e Ciclometria del Lotto.

Fornisce tutte le trasformazioni base sui numeri n in 1..90:
- fuori90: normalizzazione al range 1..90
- distanza_ciclometrica: distanza minima sulla circonferenza a 90 punti (0..45)
- figura: riduzione teosofica (1..9)
- cadenza: ultima cifra (0..9)
- decina: decina naturale (1..9 per 1-10, 11-20, ..., 81-90) e cabalistica (0..8)
- complemento_90 e complemento_91
- vertibile: inversione cifre con convenzione standard Lotto (inclusi gemelli e zerati)
- diametrale: numero a distanza 45 (+/- 45)
- diametrale_in_decina: numero nella stessa decina a distanza 5 (+/- 5)
- punto_medio_ciclometrico, simmetrico, angolo_ciclometrico
"""

from typing import Tuple, Dict, List, Optional


def fuori90(n: int) -> int:
    """
    Normalizza qualsiasi intero n (positivo, negativo o nullo) nel range del Lotto 1..90.
    In convenzione Lotto, 90 corrisponde anche allo 0.
    Esempi:
        fuori90(90) -> 90
        fuori90(91) -> 1
        fuori90(0) -> 90
        fuori90(-1) -> 89
        fuori90(180) -> 90
    """
    rem = n % 90
    return 90 if rem == 0 else rem


def distanza_ciclometrica(a: int, b: int) -> int:
    """
    Calcola la distanza ciclometrica minima tra due numeri a e b sul cerchio a 90 punti:
    dist(a, b) = min(|a - b|, 90 - |a - b|)
    Il risultato è sempre compreso tra 0 e 45.
    Esempi:
        dist(89, 1) = 2
        dist(90, 1) = 1
        dist(10, 55) = 45
        dist(14, 14) = 0
    """
    na = fuori90(a)
    nb = fuori90(b)
    diff = abs(na - nb)
    return min(diff, 90 - diff)


def figura(n: int) -> int:
    """
    Calcola la figura (radice numerologica / teosofica, 1..9):
    formula classica: (n - 1) % 9 + 1
    Esempi:
        figura(90) -> 9
        figura(9)  -> 9
        figura(19) -> 1  (1+9=10 -> 1+0=1)
        figura(78) -> 6  (7+8=15 -> 1+5=6)
    """
    val = fuori90(n)
    return (val - 1) % 9 + 1


def cadenza(n: int) -> int:
    """
    Restituisce la cadenza (ultima cifra, 0..9).
    Esempi:
        cadenza(10) -> 0, cadenza(90) -> 0
        cadenza(1)  -> 1, cadenza(81) -> 1
    """
    return fuori90(n) % 10


def decina(n: int, convenzione: str = "lotto") -> int:
    """
    Restituisce la decina del numero 1..90.
    Convenzione 'lotto' (decina naturale 1..9):
        1-10 -> 1, 11-20 -> 2, ..., 81-90 -> 9.
    Convenzione 'cabalistica' / zero (0..8 o 0..9):
        1-9 -> 0, 10-19 -> 1, ..., 80-89 -> 8, 90 -> 9.
    """
    val = fuori90(n)
    if convenzione.lower() == "lotto":
        return ((val - 1) // 10) + 1
    else:
        # Cabalistica / zero
        return val // 10 if val < 90 else 9


def complemento_90(n: int) -> int:
    """
    Restituisce il complemento a 90: (90 - n).
    Per n = 90, 90 - 90 = 0 -> normalizzato a 90.
    Esempi:
        complemento_90(1)  -> 89
        complemento_90(45) -> 45
        complemento_90(90) -> 90
    """
    val = fuori90(n)
    return fuori90(90 - val)


def complemento_91(n: int) -> int:
    """
    Restituisce il complemento a 91: (91 - n).
    Per ogni n in 1..90 il risultato è in 1..90.
    Esempi:
        complemento_91(1)  -> 90
        complemento_91(90) -> 1
        complemento_91(45) -> 46
    """
    val = fuori90(n)
    return 91 - val


# Mappa biunivoca dei vertibili tradizionali del Lotto (inclusi gemelli e numeretti/zerati)
_GEMELLI_MAP = {
    11: 19, 19: 11,
    22: 29, 29: 22,
    33: 39, 39: 33,
    44: 49, 49: 44,
    55: 59, 59: 55,
    66: 69, 69: 66,
    77: 79, 79: 77,
    88: 89, 89: 88,
}

_NUMERETTI_ZERATI_MAP = {
    1: 10, 10: 1,
    2: 20, 20: 2,
    3: 30, 30: 3,
    4: 40, 40: 4,
    5: 50, 50: 5,
    6: 60, 60: 6,
    7: 70, 70: 7,
    8: 80, 80: 8,
    9: 90, 90: 9,
}


def vertibile(n: int) -> int:
    """
    Restituisce il vertibile secondo la convenzione classica e universale del Lotto:
    - Gemelli: 11<->19, 22<->29, 33<->39, 44<->49, 55<->59, 66<->69, 77<->79, 88<->89
    - Numeretti (1..9) <-> Zerati (10..90): 1<->10, ..., 9<->90
    - Numeri a due cifre ordinarie: inversione semplice delle cifre (es. 23<->32, 57<->75)
    Garantisce biunivocità assoluta: vertibile(vertibile(n)) == n per tutti gli n in 1..90.
    """
    val = fuori90(n)
    if val in _GEMELLI_MAP:
        return _GEMELLI_MAP[val]
    if val in _NUMERETTI_ZERATI_MAP:
        return _NUMERETTI_ZERATI_MAP[val]
    # Cifre ordinarie
    c1 = val // 10
    c2 = val % 10
    rev = c2 * 10 + c1
    return fuori90(rev)


def diametrale(n: int) -> int:
    """
    Restituisce il diametrale (numero a distanza ciclometrica 45):
    diametrale(n) = n + 45 se n <= 45 altrimenti n - 45.
    È una biiezione involutoria: diametrale(diametrale(n)) == n.
    Esempi:
        diametrale(1)  -> 46
        diametrale(45) -> 90
        diametrale(46) -> 1
        diametrale(90) -> 45
    """
    val = fuori90(n)
    return val + 45 if val <= 45 else val - 45


def diametrale_in_decina(n: int) -> int:
    """
    Restituisce il diametrale in decina (spostamento di 5 unità all'interno della stessa decina naturale):
    Cifre unità 1..5: aggiunge 5 (+5).
    Cifre unità 6..0: sottrae 5 (-5).
    Esempi:
        1 <-> 6,  2 <-> 7,  3 <-> 8,  4 <-> 9,  5 <-> 10
        11 <-> 16, 15 <-> 20, 85 <-> 90
    È una biiezione involutoria: diametrale_in_decina(diametrale_in_decina(n)) == n.
    """
    val = fuori90(n)
    u = val % 10
    if 1 <= u <= 5:
        return val + 5
    else:
        return val - 5


def somma_ciclometrica(a: int, b: int) -> int:
    """Somma con regola del fuori 90."""
    return fuori90(a + b)


def differenza_ciclometrica(a: int, b: int) -> int:
    """Differenza con regola del fuori 90."""
    return fuori90(a - b)


def punti_medi_ciclometrici(a: int, b: int) -> Tuple[int, int]:
    """
    Restituisce i due punti medi (opposti diametralmente) tra a e b sul cerchio 1..90.
    Un punto medio m1 = fuori90((a + b) // 2) se la somma è pari,
    oppure fuori90((a + b + 90) // 2).
    L'altro punto medio m2 è diametrale(m1).
    """
    s = a + b
    if s % 2 == 0:
        m1 = fuori90(s // 2)
    else:
        m1 = fuori90((s + 90) // 2)
    m2 = diametrale(m1)
    return m1, m2


def simmetrico(n: int, asse: int) -> int:
    """
    Restituisce il simmetrico di n rispetto a un perno/asse ciclometrico asse:
    simmetrico = fuori90(2 * asse - n).
    """
    return fuori90(2 * asse - n)


def angolo_ciclometrico(n: int) -> float:
    """
    Restituisce l'angolo in gradi [0°, 360°) sul cerchio ciclometrico con:
    90 in alto a 12 in punto (0° o 90° in coordinate standard),
    progressione oraria:
    90 -> 0°
    1  -> 4°  (360 / 90 = 4° per passo)
    2  -> 8°
    ...
    45 -> 180°
    """
    val = fuori90(n)
    step = 360.0 / 90.0  # 4.0 gradi
    if val == 90:
        return 0.0
    return val * step
