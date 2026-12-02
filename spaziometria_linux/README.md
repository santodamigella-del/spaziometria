# Spaziometria Linux

Applicazione desktop completa e nativa per Linux dedicata all'analisi **spaziometrica**, **ciclometrica**, **statistica** e **sommativa** delle estrazioni del Lotto (1–90), ispirata alle funzionalità storiche di *Spaziometria* e *Lottoced*.

Sviluppata in **Python 3.11+** con interfaccia grafica **PyQt6 / PySide6**, cerchio ciclometrico interattivo ad alta risoluzione disegnato con **QPainter**, indicizzazione in memoria per alte prestazioni e architettura rigorosamente disaccoppiata (nessun calcolo matematico o parsing file all'interno dei widget GUI).

---

## 📁 Struttura del Progetto

```
spaziometria_linux/
├── main.py                        # Entry point dell'applicazione e inizializzazione GUI
├── requirements.txt               # Dipendenze Python (PyQt6 / PySide6, pytest, numpy)
├── README.md                      # Istruzioni d'uso, architettura e formato archivio
├── data/
│   └── archivio_esempio.csv       # Archivio di test per verifiche immediate (11 ruote)
├── core/
│   ├── __init__.py
│   ├── models.py                  # Dataclass: Estrazione, Ruota, Figura, Segnale, Esito, ArchivioLotto
│   ├── archive_loader.py          # Parser universale archivi (CSV/TXT/TSV), date, indici
│   ├── online_updater.py          # Download remoto, sincronizzazione incrementale online e merge
│   └── math_utils.py              # Fondamenti: fuori90, distanza, figura, cadenza, decina, vertibile, diametrale
├── engines/
│   ├── __init__.py
│   ├── cyclometry.py              # Motore spaziometrico: distanze, simmetrie, triangoli, rettangoli, trapezi
│   ├── spy_numbers.py             # Motore numeri e ambi spia: finestre N colpi, percentuali e colpo medio
│   ├── formulas_sums.py           # Motore formule, somme/differenze, condizioni numerologiche
│   └── backtest.py                # Simulatore storico backtest (KPI, win rate) e statistiche d'archivio
├── ui/
│   ├── __init__.py
│   ├── qt_compat.py               # Compatibilità trasparente PyQt6 / PySide6
│   ├── main_window.py             # Finestra principale con dark theme, menu, barra di stato
│   ├── dialog_aggiornamento.py    # Dialog di aggiornamento online con thread in background e log live
│   ├── tab_archivio.py            # Consultazione estrazioni, filtri e ispettore matematico
│   ├── tab_spaziometria.py        # Ricerca strutture geometriche, parametri e tabella esiti
│   ├── tab_spia.py                # Ricerca numeri/ambi spia, colpi successivi e classifica frequenze
│   ├── tab_formule.py             # Costruttore formule/somme/condizioni e simulatore backtest
│   ├── tab_statistiche.py         # Statistiche complete di frequenza, ritardo attuale e max per ruota
│   └── widget_cerchio.py          # Cerchio ciclometrico interattivo 1-90 disegnato con QPainter
└── tests/
    ├── test_math_utils.py         # Test unitari su distanze, figure, vertibili, diametrali
    ├── test_archive_loader.py     # Test su parsing archivi e filtri
    ├── test_engines.py            # Test su figure geometriche, numeri spia e formule
    ├── test_online_updater.py     # Test su download, merge incrementale e tolleranza errori di rete
    └── test_ui.py                 # Test automatici di inizializzazione della GUI (headless)
```

---

## ⚙️ Requisiti e Installazione su Linux

### Requisiti di Sistema
- **Linux** (Arch, Ubuntu, Debian, Fedora, openSUSE, EndeavourOS, ecc.)
- **Python 3.11+**
- **PyQt6** oppure **PySide6**

### Installazione delle dipendenze

#### Su Arch Linux / EndeavourOS / Manjaro:
```bash
sudo pacman -S python-pyqt6 python-pytest python-numpy
```

#### Su Ubuntu / Debian:
```bash
sudo apt install python3-pyqt6 python3-pytest python3-numpy
# Oppure tramite pip / venv:
pip install -r requirements.txt
```

---

## 🚀 Avvio dell'Applicazione

Dalla cartella principale del progetto:
```bash
cd spaziometria_linux
python3 main.py
```

All'avvio, l'applicazione carica automaticamente il dataset di esempio fornito in `data/archivio_esempio.csv`, rendendo immediatamente disponibili tutte le sezioni analitiche.

---

## 🌐 Aggiornamento Online dell'Archivio

È possibile sincronizzare e aggiornare l'archivio storico direttamente da Internet:
- **Scorciatoia da tastiera:** `Ctrl+U`
- **Menu:** `File -> Aggiorna Archivio Online...`
- **Pulsante toolbar:** `🌐 Aggiorna Archivio Online`

### Caratteristiche dell'aggiornamento online:
1. **Modalità Multi-Fonte con Auto-Fallback:** Tenta automaticamente in cascata le fonti della community (*Silop Spaziometria*, *LottoCED*, *GitHub Community*, *Xaming/Xamig*, *Estrazioni del Lotto*); se un sito è temporaneamente offline o protetto, passa al successivo in automatico.
2. **Sorgenti preimpostate selezionabili singolarmente:**
   - **LottoCED (`lottoced.com`):** Scraping web diretto dell'ultima estrazione tabellare.
   - **Xaming / Xamig (`xamig.com`):** Portale statistico con estrazioni per tutte le 11 ruote.
   - **Silop Spaziometria (`silop.it`):** Il leggendario archivio storico TXT televideo usato dagli script storici di Spaziometria.
   - **Community Spaziometria GitHub (`Estrazionales lotto.txt`):** Mirror costantemente manutenuto dalla community.
   - **Estrazioni del Lotto (`estrazionedellotto.it`):** Feed web tabellare aggiornato per ogni concorso.
   - **Archivio Ufficiale ZIP (`brightstarlottery.it`):** Download ed estrazione automatica in memoria di archivi compressi ZIP.
   - **URL Personalizzato:** Per collegarsi a qualsiasi feed o file CSV/TXT sul web.
3. **Elaborazione non bloccante:** Il download e il parsing vengono eseguiti in un thread separato in background (`QThread`), garantendo fluidità totale dell'interfaccia.
4. **Merge incrementale intelligente:** L'algoritmo confronta le nuove estrazioni con quelle già presenti per data e concorso, integrando solo i dati mancanti ed evitando duplicati.
5. **Salvataggio automatico:** Opzione per sovrascrivere o aggiornare il file CSV locale attivo.
6. **Aggiornamento istantaneo della GUI:** Al termine, tutte le 5 schede (Archivio, Spaziometria, Numeri Spia, Formule e Statistiche) si aggiornano istantaneamente con le nuove estrazioni.

---

## 📊 Formati di Archivio Supportati

Il modulo `core/archive_loader.py` rileva automaticamente formati e separatori (`;`, `,`, `\t`, spazi) ed è tollerante a righe incomplete, commenti (`#`, `//`) e anomalie:

1. **Formato Esteso (Tutte le ruote su una riga):**
   ```csv
   Concorso;Data;BA_1;BA_2;BA_3;BA_4;BA_5;CA_1;...;NZ_5
   10001;2023-01-05;12;34;56;78;90;05;17;29;41;83;...
   ```
2. **Formato Compatto (Una riga per ruota):**
   ```csv
   Data;Ruota;N1;N2;N3;N4;N5
   05/01/2023;BA;12;34;56;78;90
   05/01/2023;CA;5;17;29;41;83
   ```
3. **Formati Data supportati:**
   - `YYYY-MM-DD` (es. `2023-01-05`)
   - `DD/MM/YYYY` (es. `05/01/2023`)
   - `DD-MM-YYYY` (es. `05-01-2023`)
   - `YYYY/MM/DD` (es. `2023/01/05`)
   - `DD.MM.YYYY` (es. `05.01.2023`)

---

## 📐 Fondamenti Matematici del 90 (`core/math_utils.py`)

Tutte le trasformazioni matematiche rispettano le regole tradizionali del Lotto italiano:
- **Distanza Ciclometrica:** $\text{dist}(a, b) = \min(|a - b|,\; 90 - |a - b|)$, valore compreso in $[0, 45]$.
- **Figura (1..9):** Riduzione teosofica ricorsiva a una cifra: $(n - 1) \bmod 9 + 1$.
- **Cadenza (0..9):** $n \bmod 10$.
- **Decina Naturale (1..9):** Decine del Lotto: 1–10 (decina 1), 11–20 (decina 2), ..., 81–90 (decina 9).
- **Vertibile:** Inversione bidirezionale univoca:
  - *Numeretti & Zerati:* $1 \leftrightarrow 10, 2 \leftrightarrow 20, \dots, 9 \leftrightarrow 90$.
  - *Gemelli:* $11 \leftrightarrow 19, 22 \leftrightarrow 29, 33 \leftrightarrow 39, 44 \leftrightarrow 49, 55 \leftrightarrow 59, 66 \leftrightarrow 69, 77 \leftrightarrow 79, 88 \leftrightarrow 89$.
  - *Cifre ordinarie:* Inversione cifre (es. $23 \leftrightarrow 32, 57 \leftrightarrow 75$).
- **Diametrale:** Numero a distanza 45 ($n + 45$ se $n \le 45$, altrimenti $n - 45$).
- **Diametrale in Decina:** Spostamento di 5 unità nella medesima decina ($+5$ per unità 1..5, $-5$ per unità 6..0).
- **Complemento a 90:** $90 - n$ (con $90 \leftrightarrow 90$).
- **Complemento a 91:** $91 - n$.

---

## ⭕ Cerchio Ciclometrico Interattivo (`ui/widget_cerchio.py`)

- **Disegno con QPainter:** Rendering vettoriale anti-aliased ad altissima precisione.
- **Orientamento:** 90 in alto a ore 12, progressione oraria/antioraria invertibile con un click.
- **Rappresentazione figure:** Corde colorate, poligoni semi-trasparenti, etichette con le distanze ciclometriche calcolate su ogni corda.
- **Punti di chiusura:** Evidenziazione dorata con linee tratteggiate verso i vertici.
- **Hover interattivo:** Passando con il puntatore su qualsiasi numero compare un tooltip completo con tutte le proprietà matematiche del numero (figura, cadenza, decina, vertibile, diametrale, complementi).
- **Selezione manuale:** Cliccando sui numeri è possibile creare geometrie personalizzate al volo.
- **Esportazione PNG:** Possibilità di salvare in qualsiasi momento l'immagine ad alta risoluzione del cerchio.

---

## 🧪 Esecuzione della Suite di Test

Per eseguire i test unitari automatici:
```bash
cd spaziometria_linux
pytest tests/ -v
```
Tutti i test verificano la biunivocità dei vertibili, le distanze, il parser degli archivi, i motori ciclometrici, i numeri spia, le formule e il simulatore di backtest.
