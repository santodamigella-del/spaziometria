"""
tests/test_math_utils.py
Test unitari completi per le funzioni matematiche del 90.
"""

import pytest
from core.math_utils import (
    fuori90,
    distanza_ciclometrica,
    figura,
    cadenza,
    decina,
    complemento_90,
    complemento_91,
    vertibile,
    diametrale,
    diametrale_in_decina,
    somma_ciclometrica,
    differenza_ciclometrica,
    punti_medi_ciclometrici,
    angolo_ciclometrico,
    simmetrico
)


def test_fuori90():
    assert fuori90(90) == 90
    assert fuori90(1) == 1
    assert fuori90(91) == 1
    assert fuori90(180) == 90
    assert fuori90(181) == 1
    assert fuori90(0) == 90
    assert fuori90(-1) == 89
    assert fuori90(-89) == 1
    assert fuori90(-90) == 90
    assert fuori90(-91) == 89


def test_distanza_ciclometrica():
    assert distanza_ciclometrica(89, 1) == 2
    assert distanza_ciclometrica(1, 89) == 2
    assert distanza_ciclometrica(90, 1) == 1
    assert distanza_ciclometrica(1, 90) == 1
    assert distanza_ciclometrica(10, 55) == 45
    assert distanza_ciclometrica(12, 12) == 0
    assert distanza_ciclometrica(30, 60) == 30
    assert distanza_ciclometrica(1, 46) == 45

    # La distanza ciclometrica tra qualsiasi coppia deve essere compresa tra 0 e 45
    for a in range(1, 91):
        for b in range(1, 91):
            d = distanza_ciclometrica(a, b)
            assert 0 <= d <= 45
            assert d == distanza_ciclometrica(b, a)


def test_figura():
    assert figura(90) == 9
    assert figura(9) == 9
    assert figura(18) == 9
    assert figura(1) == 1
    assert figura(10) == 1
    assert figura(19) == 1  # 1+9=10 -> 1+0=1
    assert figura(78) == 6  # 7+8=15 -> 1+5=6
    assert figura(89) == 8  # 8+9=17 -> 1+7=8

    for n in range(1, 91):
        f = figura(n)
        assert 1 <= f <= 9
        # Verifica equivalenza con somma ricorsiva delle cifre
        val = n
        while val > 9:
            val = sum(int(c) for c in str(val))
        assert f == val


def test_cadenza():
    assert cadenza(10) == 0
    assert cadenza(90) == 0
    assert cadenza(1) == 1
    assert cadenza(81) == 1
    assert cadenza(57) == 7

    for n in range(1, 91):
        c = cadenza(n)
        assert 0 <= c <= 9
        assert c == n % 10


def test_decina():
    # Convenzione naturale del Lotto: 1-10 -> 1, ..., 81-90 -> 9
    assert decina(1) == 1
    assert decina(10) == 1
    assert decina(11) == 2
    assert decina(20) == 2
    assert decina(81) == 9
    assert decina(90) == 9

    # Cabalistica (0..8 o 9)
    assert decina(1, "cabalistica") == 0
    assert decina(9, "cabalistica") == 0
    assert decina(10, "cabalistica") == 1
    assert decina(89, "cabalistica") == 8


def test_complemento_90_91():
    assert complemento_90(1) == 89
    assert complemento_90(89) == 1
    assert complemento_90(45) == 45
    assert complemento_90(90) == 90

    assert complemento_91(1) == 90
    assert complemento_91(90) == 1
    assert complemento_91(45) == 46


def test_vertibile():
    # Numeretti <-> Zerati
    assert vertibile(1) == 10
    assert vertibile(10) == 1
    assert vertibile(9) == 90
    assert vertibile(90) == 9

    # Gemelli
    assert vertibile(11) == 19
    assert vertibile(19) == 11
    assert vertibile(22) == 29
    assert vertibile(88) == 89
    assert vertibile(89) == 88

    # Cifre ordinarie
    assert vertibile(23) == 32
    assert vertibile(32) == 23
    assert vertibile(57) == 75
    assert vertibile(75) == 57

    # Biunivocità garantita su tutti i 90 numeri
    for n in range(1, 91):
        v = vertibile(n)
        assert 1 <= v <= 90
        assert vertibile(v) == n, f"Involuzione fallita per n={n}, v={v}, v(v)={vertibile(v)}"


def test_diametrale():
    assert diametrale(1) == 46
    assert diametrale(45) == 90
    assert diametrale(46) == 1
    assert diametrale(90) == 45

    for n in range(1, 91):
        d = diametrale(n)
        assert 1 <= d <= 90
        assert distanza_ciclometrica(n, d) == 45
        assert diametrale(d) == n


def test_diametrale_in_decina():
    assert diametrale_in_decina(1) == 6
    assert diametrale_in_decina(6) == 1
    assert diametrale_in_decina(5) == 10
    assert diametrale_in_decina(10) == 5
    assert diametrale_in_decina(85) == 90
    assert diametrale_in_decina(90) == 85

    for n in range(1, 91):
        dd = diametrale_in_decina(n)
        assert 1 <= dd <= 90
        assert decina(dd) == decina(n)
        assert diametrale_in_decina(dd) == n


def test_altre_operazioni():
    assert somma_ciclometrica(40, 50) == 90
    assert somma_ciclometrica(45, 46) == 1
    assert differenza_ciclometrica(10, 20) == 80  # 10 - 20 = -10 -> 80

    m1, m2 = punti_medi_ciclometrici(10, 30)
    assert m1 == 20
    assert m2 == diametrale(20)

    # Angolo
    assert angolo_ciclometrico(90) == 0.0
    assert angolo_ciclometrico(1) == 4.0
    assert angolo_ciclometrico(45) == 180.0

    # Simmetrico
    assert simmetrico(10, 20) == 30
