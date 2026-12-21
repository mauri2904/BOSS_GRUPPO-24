
# BOSS – Gruppo 24
## Libreria Multi-Object Tracking

### Descrizione

La libreria è stata sviluppata per il progetto BOSS e consente
di eseguire il Multi-Object Tracking (MOT), associando ai
rilevamenti degli oggetti identificativi di traccia (`track_id`).

Sono disponibili tre algoritmi:

- **IoU Tracker:** associa i rilevamenti attraverso la
  sovrapposizione delle bounding box.
- **DeepSORT:** utilizza informazioni sul movimento
  e caratteristiche visive degli oggetti.
- **ByteTrack:** associa i rilevamenti considerando
  differenti livelli di confidenza.

La libreria permette inoltre di applicare tre
funzionalità opzionali:

- Class Voting
- Smoothing
- Border Management

### Architettura

La piattaforma BOSS utilizza cinque Design Pattern.

**Strategy**

L'interfaccia astratta `TrackingStrategy` definisce
il metodo comune `update()`.

Le classi `IoUStrategy`, `DeepSORTStrategy` e
`ByteTrackStrategy` implementano tale interfaccia.

Il `TrackingContext` esegue il tracking utilizzando
la strategia selezionata.

**Adapter**

La classe astratta `DetectionAdapter` definisce
il metodo `get_input_path()`.

Sono presenti tre adattatori:

- `MOT17Adapter`: converte i rilevamenti MOTChallenge
  nel formato BOSS.
- `YOLOAdapter`: genera rilevamenti attraverso YOLOv8n
  e li salva nel formato BOSS.
- `BOSSAdapter`: utilizza direttamente un file
  già disponibile nel formato BOSS.

**Decorator**

I decoratori `ClassVotingDecorator`,
`SmoothingDecorator` e `BorderDecorator` aggiungono
funzionalità alle strategie senza modificare
gli algoritmi originali.

**Observer**

Il `TrackingContext` notifica gli osservatori
registrati dopo il tracking di ciascun frame.

Gli osservatori consentono di salvare i risultati
e raccogliere informazioni sui tempi e sulla
stabilità del tracking.

**Template Method**

Nell'applicazione completa BOSS, il Template Method
è utilizzato per organizzare la valutazione Full
Frame Rate e Reduced Frame Rate.

Le classi `EvaluationTemplate`, `FullRateEvaluation`
e `ReducedRateEvaluation` si trovano nel modulo
`evaluation_template.py` dell'applicazione principale.

La valutazione mediante TrackEval non fa parte
del pacchetto installabile dei tracker.

### Requisiti

- Python 3.11 o successivo compatibile
- Dipendenze indicate nel file `pyproject.toml`

### Installazione

Aprire PowerShell nella cartella principale del progetto.

Installare la libreria:

```powershell
py -3.11 -m pip install .
```

### Formato dei rilevamenti

Ogni rilevamento viene rappresentato da un dizionario:

```python
detection = {
    "bbox_xyxy": [100, 120, 160, 240],
    "cls": "person",
    "score": 0.95
}
```

Dopo l'esecuzione del tracking, ai rilevamenti
associati viene aggiunto il campo `track_id`.

### Utilizzo della libreria

Esempio con IoU Tracker:

```python
from tracking_strategies import create_strategy
from tracking_context import TrackingContext

strategy = create_strategy("iou", (480, 640))
context = TrackingContext(strategy)

detections = [
    {
        "bbox_xyxy": [100, 120, 160, 240],
        "cls": "person",
        "score": 0.95
    }
]

results = context.update(detections)

print(results)
```

Per utilizzare ByteTrack:

```python
strategy = create_strategy("bytetrack", (480, 640))
```

Per utilizzare DeepSORT:

```python
strategy = create_strategy("deepsort", (480, 640))
```

DeepSORT richiede anche l'immagine del frame
durante la chiamata `context.update()`:

```python
results = context.update(detections, frame=frame)
```

### Utilizzo dei Decorator

Esempio con Smoothing:

```python
from tracking_strategies import create_strategy
from tracking_context import TrackingContext
from decorators.smoothing_decorator import SmoothingDecorator

strategy = create_strategy("iou", (480, 640))

strategy = SmoothingDecorator(
    strategy,
    alpha=0.5
)

context = TrackingContext(strategy)
```

### Utilizzo degli Adapter

Esempio di conversione di una sequenza MOT17:

```python
from detection_adapters import MOT17Adapter

adapter = MOT17Adapter("percorso/alla/sequenza")
input_path = adapter.get_input_path()

print(input_path)
```

Il file restituito contiene i rilevamenti
nel formato JSONL utilizzato da BOSS.

### Esempio eseguibile

Nella cartella `examples` è presente
il file `example_iou.py`, che mostra
il tracking di tre frame consecutivi
con IoU e Smoothing.

Esecuzione:

```powershell
py -3.11 examples\example_iou.py
```

### Test

I test sono contenuti nella cartella `tests`.

Esecuzione:

```powershell
py -3.11 -m unittest discover -s tests -v
```

### Creazione del pacchetto installabile

Installare il modulo `build`:

```powershell
py -3.11 -m pip install build
```

Generare la distribuzione wheel:

```powershell
py -3.11 -m build --wheel
```

Il pacchetto viene generato nella cartella `dist`.

### Ambito della libreria

Il pacchetto installabile comprende:

- Algoritmi IoU, DeepSORT e ByteTrack
- Strategy e TrackingContext
- Decorator
- Observer
- Adapter delle sorgenti MOT17, YOLOv8n e BOSS

Il dataset MOT17, la GUI, i benchmark completi,
la valutazione TrackEval e la generazione dei grafici
restano parte dell'applicazione BOSS.

Ogni nuovo esperimento richiede una nuova istanza
del tracker, per evitare di riutilizzare lo stato
delle tracce precedenti.
