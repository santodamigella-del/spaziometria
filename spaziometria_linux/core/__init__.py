"""
core package: modelli dati, utilità matematiche e caricamento archivi estrazioni.
"""
from .models import (
    Estrazione, Ruota, Figura, SegnaleCiclometrico, Segnale,
    EsitoColpo, Esito, ArchivioLotto, RUOTE_STANDARD, RUOTE_TUTTE
)
from .online_updater import OnlineUpdater, UpdateResult, FONTI_PREDEFINITE
from .math_utils import (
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
    simmetrico,
    angolo_ciclometrico
)
