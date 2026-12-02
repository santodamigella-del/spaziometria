# Spaziometria Linux

Applicazione desktop per Linux dedicata alla consultazione e all’analisi degli archivi del Lotto italiano. Il progetto offre strumenti per esplorare le estrazioni e sperimentare metodi di analisi **spaziometrica, ciclometrica e statistica**, con un’interfaccia grafica in italiano.

Il programma è ispirato, per ambito e tipologia di strumenti, a **Spaziometria di LottoCED**; è un progetto indipendente e non ufficiale, non affiliato né approvato da LottoCED. Il codice e i materiali di questo repository sono distribuiti secondo la licenza indicata in [`LICENSE`](LICENSE).

> **Importante:** il software analizza dati storici a scopo informativo e sperimentale. Le statistiche e le elaborazioni non prevedono le estrazioni future e non garantiscono vincite. Il gioco può comportare perdite economiche: usalo con responsabilità.

## Indice

- [Caratteristiche principali](#caratteristiche-principali)
- [Requisiti](#requisiti)
- [Installazione e avvio](#installazione-e-avvio)
- [Archivio delle estrazioni](#archivio-delle-estrazioni)
- [Aggiornamento online](#aggiornamento-online)
- [Strumenti di analisi](#strumenti-di-analisi)
- [Struttura del progetto](#struttura-del-progetto)
- [Test](#test)
- [Documentazione](#documentazione)
- [Licenza e attribuzioni](#licenza-e-attribuzioni)

## Caratteristiche principali

- Interfaccia desktop per Linux realizzata con Python e Qt (PyQt6 o PySide6, secondo la configurazione disponibile).
- Consultazione degli archivi delle estrazioni e caricamento di dati da file.
- Analisi di distanze, figure e configurazioni geometriche nel quadro numerico 1–90.
- Strumenti statistici e tecniche di ricerca basati sugli archivi disponibili.
- Cerchio ciclometrico interattivo per visualizzare numeri e relazioni geometriche.
- Possibilità di aggiornare l’archivio tramite le fonti online configurate nell’applicazione.
- Componenti separati per interfaccia, caricamento e gestione dati, calcoli e motori di analisi.

Le funzioni disponibili possono variare con la versione del progetto. Per una guida operativa più estesa consulta [`spaziometria_linux/README.md`](spaziometria_linux/README.md).

## Requisiti

- Una distribuzione Linux desktop.
- Python 3.11 o successivo.
- `pip` e, per l’interfaccia grafica, PyQt6. Il codice Qt include un livello di compatibilità con PySide6.

## Installazione e avvio

Clona il repository e spostati nella cartella del progetto:

```bash
git clone https://github.com/santodamigella-del/spaziometria.git
cd spaziometria
```

Installa le dipendenze Python dichiarate dal progetto:

```bash
python3 -m pip install -r spaziometria_linux/requirements.txt
```

Avvia l’applicazione con lo script incluso:

```bash
bash avvia_spaziometria.sh
```

In alternativa, esegui direttamente il programma:

```bash
cd spaziometria_linux
python3 main.py
```

Se la tua distribuzione gestisce PyQt6 tramite pacchetti di sistema, puoi installare le dipendenze grafiche dal gestore pacchetti e poi avviare il programma con uno dei comandi qui sopra. Se l’avvio segnala una libreria Qt mancante, verifica che PyQt6 o PySide6 sia installato nell’ambiente Python usato per eseguire l’applicazione.

## Archivio delle estrazioni

Il programma include un archivio di esempio nella cartella `spaziometria_linux/data/`, utile per esplorare l’applicazione. Puoi inoltre caricare un archivio compatibile dal computer.

Il caricatore è pensato per riconoscere archivi testuali in formati comuni, tra cui CSV, TSV e TXT, con separatori come punto e virgola, virgola, tabulazione o spazi. Sono documentati sia il formato esteso (più ruote per riga) sia il formato compatto (una ruota per riga). I dettagli dei campi, delle date e degli esempi sono nella [guida Linux](spaziometria_linux/README.md#-formati-di-archivio-supportati).

Prima di usare un archivio personale, controlla che date, ruote e numeri siano corretti: elaborazioni e statistiche dipendono dalla qualità dei dati caricati.

## Aggiornamento online

La guida dell’applicazione descrive una funzione per cercare e integrare estrazioni online tramite il dialogo di aggiornamento. L’elaborazione è progettata per essere eseguita in background e per integrare i dati nuovi con l’archivio locale evitando duplicati.

Le fonti remote e la loro disponibilità possono cambiare nel tempo; l’aggiornamento richiede una connessione Internet e dipende dai servizi esterni. Verifica sempre i risultati importati prima di utilizzarli. Per le istruzioni dettagliate e le opzioni disponibili, consulta la sezione [Aggiornamento Online dell’Archivio](spaziometria_linux/README.md#-aggiornamento-online-dellarchivio).

## Strumenti di analisi

L’applicazione organizza le funzioni in schede e moduli distinti. In base ai componenti presenti nel progetto, gli strumenti comprendono:

- **Archivio:** consultazione delle estrazioni e analisi dei dati caricati.
- **Spaziometria e ciclometria:** ricerca di relazioni e configurazioni tra numeri, con distanze e forme geometriche.
- **Numeri spia e tecniche spia:** analisi di ricorrenze e osservazione delle estrazioni successive secondo i parametri selezionati.
- **Formule e formazioni:** strumenti per lavorare con somme, differenze, formazioni classiche e condizioni numeriche.
- **Piramide:** elaborazioni e visualizzazioni tramite la struttura a piramide.
- **Tabellone analitico e statistiche:** lettura delle frequenze e dei ritardi nell’archivio.
- **Script e sistemi ridotti:** componenti per eseguire metodi e configurazioni presenti nel progetto.
- **Cerchio ciclometrico:** visualizzazione grafica delle relazioni tra numeri da 1 a 90.

Questi strumenti servono a esplorare i dati e confrontare metodi; i risultati sono descrittivi e non costituiscono previsioni affidabili delle estrazioni.

## Struttura del progetto

```text
.
├── README.md
├── LICENSE
├── avvia_spaziometria.sh
├── Guida_Spaziometria_Linux.pdf
├── metodi_script/              # Metodi e script del progetto
└── spaziometria_linux/
    ├── main.py                 # Avvio dell’applicazione
    ├── requirements.txt        # Dipendenze Python
    ├── README.md               # Guida operativa e dettagli tecnici
    ├── core/                   # Modelli, archivio, date e utilità
    ├── data/                   # Dati di esempio
    ├── engines/                # Motori e metodi di analisi
    ├── tests/                  # Test automatici
    └── ui/                     # Interfaccia grafica e componenti visuali
```

## Test

Dalla cartella dell’applicazione, installa le dipendenze e avvia i test con `pytest`:

```bash
cd spaziometria_linux
python3 -m pytest tests/ -v
```

## Documentazione

- [Guida dettagliata dell’applicazione](spaziometria_linux/README.md)
- [Guida PDF per Linux](Guida_Spaziometria_Linux.pdf)

## Licenza e attribuzioni

Il repository include una licenza GNU GPL v3.0; consulta [`LICENSE`](LICENSE) per i termini completi. Spaziometria Linux è un progetto indipendente a scopo di studio e analisi statistica. I nomi di prodotti e servizi di terze parti appartengono ai rispettivi titolari.
