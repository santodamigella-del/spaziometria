"""
engines package: motori di calcolo analitico, ciclometrico, numeri spia, formule e backtest.
"""
from .cyclometry import CyclometryEngine
from .spy_numbers import SpyNumbersEngine, RisultatoAnalisiSpia, OccorrenzaSpia, StatisticaNumeroUscito, StatisticaAmboUscito
from .formulas_sums import (
    FormulaEvaluator, RegolaSommativa, CondizioneRegola, PrevisioneFormula, TermineFormula
)
from .backtest import (
    BacktestEngine, StatisticheArchivioEngine, ReportBacktest, DettaglioCasoBacktest, StatisticaNumeroArchivio
)
from .spy_technique import (
    TecnicaSpieIAEngine, RisultatoTecnicaSpieIA, NumeroSceltoDettaglio, CasoTecnicaDettaglio
)
from .tabellone_analitico import (
    TabelloneAnaliticoEngine, RisultatoTabelloneAnalitico, TabelloneRuotaCompleto,
    RigaTabelloneRuota, Sincronismo, NumeroTabellone
)
from .formazioni_classiche import (
    FormazioniClassicheEngine, StatisticaFormazione, genera_dizionario_formazioni
)
from .pyramid import (
    PyramidEngine, RisultatoPiramide, LivelloPiramide
)
from .script_engine import (
    ScriptEngine, RisultatoScriptTecnica, CasoGiocataScript, SCRIPT_PREDEFINITI
)
