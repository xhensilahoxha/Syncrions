# ⬡ Syncrion

**Industrial Production Scheduling and Optimization**

Syncrion is a Python application that plans how jobs move through machines in a simulated factory. Each job has operations that must happen in a particular order, and different machines may be able to perform the same operation in different amounts of time.

As the number of jobs grows, arranging everything by hand becomes difficult. Syncrion generates schedules automatically, compares a simple scheduling approach with mathematical optimization, and shows what happens when a machine stops working.

## Get started

You will need **Python**, **Git**, and a terminal. **VS Code** is recommended, but optional. This guide uses Windows PowerShell.

| Install | Where to get it | Why you need it |
|---|---|---|
| Python 3 | [python.org/downloads](https://www.python.org/downloads/) | Runs the application |
| Git | [git-scm.com/downloads](https://git-scm.com/downloads) | Downloads the project |
| VS Code (optional) | [code.visualstudio.com](https://code.visualstudio.com/) | Makes editing and running the code easier |

**1. Download the project.** The GitHub repository is currently private, so you must have access to it and sign in when prompted.

```powershell
git clone https://github.com/xhensilahoxha/Syncrions.git
cd Syncrions
```

**2. Create a virtual environment and install the project.** Run these commands in the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

If PowerShell blocks activation, you can run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` and try the activation command again. This only changes the policy for the current PowerShell session.

**3. Start the dashboard.**

```powershell
python -m streamlit run app/dashboard.py
```

Streamlit will show a local address (usually `http://localhost:8501`). Open it in your browser if it does not open automatically. Press **Ctrl+C** in the terminal to stop the app.

> The installation command relies on the dependencies declared in `pyproject.toml`. If Streamlit or another package is reported missing, check that file and install the missing dependency before rerunning the command.

## How the scheduling problem works

A **job** is an order, and an **operation** is one step required to complete that order. A **machine** performs an operation. Operations must follow the correct sequence, and a machine cannot process two operations simultaneously.

```mermaid
flowchart LR
    A[Job 1] --> B[Operation 1]
    B --> C[Operation 2]
    C --> D[Operation 3]
    E[Machine options] --> B
    E --> C
    E --> D
```

The application uses a **random seed** to generate reproducible scenarios. With the same number of machines, jobs, and seed, you can compare scheduling methods on the same production problem.

## What you can do in the dashboard

| Section | What it does |
|---|---|
| **Production Scheduling** | Creates a schedule and shows when each operation runs on each machine. |
| **Compare Objectives** | Compares Greedy scheduling with two CP-SAT optimization objectives. |
| **Disruption & Recovery** | Simulates machine downtime or failure and shows the revised schedule. |

### Scheduling methods and objectives

**Greedy** creates a schedule by making decisions step by step. It is fast, but it does not guarantee the best result. **CP-SAT**, from Google OR-Tools, searches mathematically for good schedules while respecting production constraints.

| CP-SAT objective | What it prioritizes |
|---|---|
| **Makespan** | Finishing the entire production schedule as early as possible. |
| **Deadline-aware** | Reducing delivery delays first, then reducing the overall completion time. |

A schedule can finish earlier overall and still make one or more orders late. This is why Syncrion lets you compare both objectives.

### When a machine becomes unavailable

```mermaid
flowchart TD
    A[Machine unavailable] --> B[Planned downtime]
    A --> C[Dynamic rescheduling]
    A --> D[Failure during operation]
    B --> E[Plan around known downtime]
    C --> F[Keep completed or ongoing work where applicable and replan the rest]
    D --> G[Account for lost partial work and restart interrupted operations]
```

The revised schedule is shown alongside the original. Operations already completed or otherwise fixed are preserved; other operations can be reassigned or moved to different times.

### Reading the results

| Measure | Meaning |
|---|---|
| **Makespan** | When the last operation finishes. |
| **Total tardiness** | Total amount of time jobs finish after their due dates. |
| **Late jobs** | Number of jobs completed after their deadlines. |
| **Machine utilization** | How much of the available schedule time machines are working. |
| **Solve time** | How long the algorithm took to compute a schedule. |

The **Gantt chart** shows operations on machine timelines. The deadline table shows each job's due date, completion time, and delay.

## How the code is organized

```text
Syncrions/
├── app/dashboard.py            # Streamlit interface
├── src/optiflow/
│   ├── models.py               # Jobs, operations, and machines
│   ├── simulator.py            # Synthetic production scenarios
│   ├── scheduler.py            # Greedy scheduling
│   ├── optimizer.py            # CP-SAT optimization
│   ├── rescheduling.py         # Machine disruption recovery
│   └── metrics.py              # Schedule validation and metrics
├── benchmarks/benchmark_suite.py
├── tests/                      # Automated correctness tests
├── run_experiment.py
└── pyproject.toml
```

The internal Python package is still named `optiflow`; **Syncrion** is the application and repository name. This does not affect how the application runs.

```mermaid
flowchart LR
    A[Generate scenario] --> B[Greedy and CP-SAT]
    B --> C[Validate and measure]
    C --> D[Display schedules]
    D --> E[Optional disruption]
    E --> F[Replan and compare]
```

## Experiments and tests

The **benchmarks** compare the scheduling methods on several reproducible scenarios. The project uses three machine/job configurations with three random seeds each, giving **nine scenarios**. Results can be compared using makespan, tardiness, utilization, and computation time. These experiments help explain the trade-offs between methods; they do not establish that one algorithm is best for every factory.

The **pytest tests** serve a different purpose: they check whether scenario generation, machine constraints, operation order, optimization, and rescheduling behave as expected.

Run them separately from the project folder:

```powershell
python -m pytest -v
python benchmarks/benchmark_suite.py
```

You can also run a simple experiment with:

```powershell
python run_experiment.py
```

## Technologies and scope

Syncrion uses **Python**, **Google OR-Tools**, **Streamlit**, **Plotly**, **pandas**, and **pytest**. It is a learning and portfolio project built around **simulated production data**. It demonstrates scheduling and recovery methods rather than controlling a real factory. Using it in production would require real manufacturing data, additional constraints, and broader validation.



# ⬡ Syncrion

**Industrielle Produktionsplanung und -optimierung**

Syncrion ist eine Python-Anwendung, mit der sich Produktionsabläufe in einer simulierten Fabrik planen und vergleichen lassen. Mehrere Aufträge müssen auf verschiedenen Maschinen bearbeitet werden. Dabei sind die Reihenfolge der Arbeitsgänge, die Verfügbarkeit der Maschinen und die Liefertermine zu beachten.

Syncrion erstellt solche Pläne automatisch und zeigt, wie sich unterschiedliche Optimierungsziele und Maschinenstörungen auf die Produktion auswirken.

## Schnellstart unter Windows

### Voraussetzungen

Für die Nutzung benötigen Sie:

- [Python 3.11 oder neuer](https://www.python.org/downloads/)
- Eine Internetverbindung für die einmalige Installation der benötigten Python-Bibliotheken

[Visual Studio Code](https://code.visualstudio.com/) ist zum Ansehen und Bearbeiten des Quellcodes hilfreich, aber nicht erforderlich.

Bei der Python-Installation sollte die Option **„Add Python to PATH“** aktiviert werden.

### 1. Projektordner öffnen

Falls Sie Syncrion als ZIP-Datei erhalten haben, entpacken Sie diese zunächst.

Öffnen Sie anschließend den Ordner `Syncrion` im Datei-Explorer.

Klicken Sie oben in die Adressleiste, geben Sie `powershell` ein und drücken Sie die Eingabetaste.

Dadurch öffnet sich ein Terminal direkt im Projektordner.

### 2. Virtuelle Python-Umgebung erstellen

Führen Sie im Terminal folgenden Befehl aus:

```powershell
python -m venv .venv
```

Die virtuelle Umgebung sorgt dafür, dass die benötigten Bibliotheken getrennt von anderen Python-Projekten installiert werden.

### 3. Benötigte Bibliotheken installieren

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Dabei werden unter anderem Google OR-Tools, Streamlit, Pandas, NumPy, Plotly und Pytest installiert.

Die erste Installation kann einige Minuten dauern.

### 4. Anwendung starten

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/dashboard.py
```

Die Anwendung öffnet sich normalerweise automatisch im Browser.

Falls das nicht geschieht, verwenden Sie die lokale Adresse, die im Terminal angezeigt wird, beispielsweise:

`http://localhost:8501`

Um die Anwendung zu beenden, drücken Sie im Terminal **Strg + C**.

**Bei späteren Starts** müssen die Bibliotheken normalerweise nicht erneut installiert werden. Öffnen Sie einfach den Projektordner und führen Sie den Startbefehl aus Schritt 4 aus.

---

## Was wird geplant?

Syncrion bildet eine vereinfachte Produktionsumgebung mit Maschinen, Aufträgen und Arbeitsgängen ab.

| Begriff | Bedeutung |
|---|---|
| **Auftrag** | Ein Produktionsauftrag, der mehrere Arbeitsgänge umfassen kann. |
| **Arbeitsgang** | Ein einzelner Bearbeitungsschritt innerhalb eines Auftrags. |
| **Maschine** | Ein verfügbares Betriebsmittel, auf dem Arbeitsgänge ausgeführt werden. |
| **Liefertermin** | Zeitpunkt, bis zu dem ein Auftrag fertig sein soll. |

Ein Arbeitsgang darf erst beginnen, wenn sein Vorgänger abgeschlossen ist. Gleichzeitig kann eine Maschine immer nur einen Arbeitsgang bearbeiten.

```mermaid
flowchart LR
    A[Auftrag] --> B[Arbeitsgang 1]
    B --> C[Arbeitsgang 2]
    C --> D[Arbeitsgang 3]
```

Einzelne Arbeitsgänge können auf mehreren geeigneten Maschinen ausgeführt werden. Syncrion berücksichtigt diese Möglichkeiten bei der Planung.

## Welche Verfahren werden verglichen?

| Verfahren | Vorgehen |
|---|---|
| **Greedy-Verfahren** | Erstellt schnell einen gültigen Produktionsplan und trifft Entscheidungen Schritt für Schritt. Eine optimale Lösung wird nicht garantiert. |
| **CP-SAT** | Verwendet mathematische Optimierung mit Google OR-Tools und berücksichtigt die Planungsbedingungen gemeinsam. |

CP-SAT wird mit zwei unterschiedlichen Optimierungszielen ausgeführt:

- **Gesamtdauer minimieren:** Die gesamte Produktion soll möglichst früh abgeschlossen werden.
- **Liefertermine priorisieren:** Zunächst werden die gesamten Verspätungen minimiert. Anschließend wird versucht, die Gesamtdauer weiter zu verkürzen.

Alle Verfahren verwenden dasselbe Produktionsszenario, damit die Ergebnisse miteinander verglichen werden können.

```mermaid
flowchart TD
    A[Produktionsszenario] --> B[Greedy]
    A --> C[CP-SAT: Gesamtdauer]
    A --> D[CP-SAT: Liefertermine]
    B --> E[Ergebnisse vergleichen]
    C --> E
    D --> E
```

## Was passiert bei einer Maschinenstörung?

In der Anwendung können drei Situationen untersucht werden:

| Situation | Verhalten der Anwendung |
|---|---|
| **Geplanter Stillstand** | Ein bereits bekannter Zeitraum wird bei der Produktionsplanung berücksichtigt. |
| **Dynamische Neuplanung** | Eine Maschine fällt während ihres Leerlaufs aus. Bereits begonnene, nicht betroffene Arbeitsgänge bleiben erhalten. |
| **Ausfall während eines Arbeitsgangs** | Die bisherige Teilbearbeitung auf der ausgefallenen Maschine geht verloren. Der betroffene Arbeitsgang beginnt nach der Reparatur erneut. |

Nach einer Störung berechnet Syncrion einen neuen Produktionsplan unter Berücksichtigung der veränderten Maschinenverfügbarkeit.

Der ursprüngliche und der neue Zeitplan werden als **Gantt-Diagramme** dargestellt. Darin sind die Arbeitsgänge, Maschinenstillstände und gegebenenfalls verlorene Bearbeitungszeiten erkennbar.

## Kennzahlen und Auswertung

Um die verschiedenen Produktionspläne miteinander vergleichen zu können, berechnet Syncrion mehrere Kennzahlen.

| Kennzahl | Bedeutung |
|---|---|
| **Gesamtdauer (Makespan)** | Zeitpunkt, zu dem der letzte Arbeitsgang abgeschlossen wird. |
| **Gesamte Verspätung** | Summe der Zeitüberschreitungen aller verspäteten Aufträge. |
| **Verspätete Aufträge** | Anzahl der Aufträge, die nach ihrem Liefertermin fertig werden. |
| **Maschinenauslastung** | Prozentualer Anteil der Bearbeitungszeit an der gesamten Produktionsdauer. |
| **Rechenzeit** | Zeit, die das jeweilige Planungsverfahren für die Berechnung benötigt. |

Für jeden Auftrag lassen sich außerdem der Liefertermin, die tatsächliche Fertigstellungszeit und eine mögliche Verspätung einsehen.

Die Produktionspläne und Auswertungen können direkt aus der Anwendung als **CSV-Dateien** heruntergeladen werden.

---

## Projektaufbau

Das Projekt ist in mehrere Module aufgeteilt. Dadurch lassen sich die Benutzeroberfläche, die Produktionsplanung und die Tests getrennt voneinander bearbeiten.

```text
Syncrion/
│
├── app/
│   └── dashboard.py
│
├── src/
│   └── syncrion/
│       ├── __init__.py
│       ├── models.py
│       ├── simulator.py
│       ├── scheduler.py
│       ├── optimizer.py
│       ├── metrics.py
│       └── rescheduling.py
│
├── benchmarks/
│   └── benchmark_suite.py
│
├── tests/
│
├── run_experiment.py
├── pyproject.toml
├── .gitignore
└── README.md
```

| Datei oder Ordner | Aufgabe |
|---|---|
| `app/dashboard.py` | Benutzeroberfläche von Syncrion |
| `models.py` | Datenmodelle und Überprüfung der Eingaben |
| `simulator.py` | Erzeugung reproduzierbarer Produktionsszenarien |
| `scheduler.py` | Heuristische Produktionsplanung |
| `optimizer.py` | Mathematische Optimierung mit CP-SAT |
| `metrics.py` | Berechnung der Kennzahlen und Überprüfung der Produktionspläne |
| `rescheduling.py` | Neuplanung nach Maschinenstörungen |
| `benchmarks/` | Vergleich verschiedener Planungsverfahren |
| `tests/` | Automatisierte Funktionstests |
| `run_experiment.py` | Einfacher Vergleich zwischen Greedy und CP-SAT |
| `pyproject.toml` | Projektkonfiguration und benötigte Python-Bibliotheken |

Die technischen Modul- und Funktionsnamen sind auf Englisch gehalten. Die Benutzeroberfläche, Erklärungen und Fehlermeldungen sind auf Deutsch.

## Tests und Experimente ausführen

Zusätzlich zur Benutzeroberfläche enthält Syncrion automatisierte Tests und Vergleichsexperimente.

### Automatisierte Tests

Die Tests überprüfen unter anderem:

- Die korrekte Erstellung von Produktionsszenarien
- Die Reihenfolge der Arbeitsgänge
- Die Einhaltung der Maschinenkapazitäten
- Die Berechnung der Produktionskennzahlen
- Die Behandlung von Maschinenstillständen
- Die Neuplanung nach einem Maschinenausfall

Führen Sie im Projektordner folgenden Befehl aus:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### Vergleichsexperimente

Die Vergleichsexperimente untersuchen das Greedy-Verfahren und beide CP-SAT-Optimierungsziele anhand mehrerer reproduzierbarer Produktionsszenarien.

Dafür werden drei Konfigurationen mit jeweils drei Zufallswerten verwendet. Insgesamt entstehen neun unterschiedliche Produktionsszenarien.

Starten Sie die Experimente mit:

```powershell
.\.venv\Scripts\python.exe benchmarks/benchmark_suite.py
```

Die Ergebnisse werden als CSV-Dateien im Verzeichnis `benchmarks` gespeichert.

### Einzelnen Vergleich ausführen

Für einen einfachen Vergleich zwischen Greedy und CP-SAT verwenden Sie:

```powershell
.\.venv\Scripts\python.exe run_experiment.py
```

Die Ergebnisse werden direkt im Terminal angezeigt.

---

## Grenzen des Projekts

Syncrion arbeitet mit **synthetisch erzeugten Produktionsdaten** und dient als Prototyp zur Untersuchung unterschiedlicher Planungsverfahren.

Die Anwendung zeigt, wie mathematische Optimierung bei der Produktionsplanung unterstützen kann. Für einen Einsatz in einer realen Fabrik wären zusätzliche Datenanbindungen, betriebliche Randbedingungen und eine umfassende Validierung erforderlich.
