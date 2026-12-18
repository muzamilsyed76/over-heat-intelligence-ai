# Over Heat Intelligence AI — Predictive Maintenance Platform

A full-stack Flask web application that analyses industrial sensor data, warns of possible machine failure 24 hours ahead, detects unusual readings and manages alerts and maintenance. Developed from **Project Overheat**, a Data Science internship project at Internship Studio.

*Intelligent Industrial Monitoring. Predictive Insights. Smarter Maintenance.*

**Live demo:** https://over-heat-intelligence-ai.onrender.com

> **About the live demo:** it runs on a free hosting plan. It sleeps when idle, so the first visit can take about a minute. It has no login, so all visitors share the same data, and saved data resets when the service restarts. Please do not upload confidential files. For regular use, run it on your own computer (see [Installation](#installation)).

## Contents
[Features](#features) · [Internship Project](#internship-project) · [Machine Learning Models](#machine-learning-models) · [Architecture](#architecture) · [Screenshots](#screenshots) · [Tech Stack](#tech-stack) · [Installation](#installation) · [Data Format](#data-format) · [Testing](#testing) · [Project Structure](#project-structure) · [Pages and API](#pages) · [Security](#security) · [Limitations](#known-limitations) · [Roadmap](#roadmap)

## Features

| Area | What it does |
|---|---|
| **Overview** | KPIs, machine health distribution, sensor trends, recent events and predictions, with machine, date and source filters. |
| **Data Studio** | CSV/Excel upload with drag and drop, column mapping, preview, data quality score, statistics, correlation heatmap, outliers, histograms and cleaned data download. |
| **Machine Centre** | Fleet table with search, machine profiles, reading history, alerts, maintenance and comparison of up to six machines. |
| **Live Monitoring** | Three simulated machines with start, pause, resume, stop, reset, speed control, live charts and saved run history. |
| **AI Lab** | Internship model, enhanced models, anomaly timeline, manual check, what-if analysis, keyword data assistant and feature importance. |
| **Operations** | Alert filters, acknowledge, resolve and notes. Maintenance records with priority, overdue tracking and month calendar. |
| **Reports** | Full, quality, health, prediction, anomaly, maintenance and simulation reports with preview, PDF and CSV export. |
| **Documentation & System** | User guide, methodology, data dictionary, API notes, live system checks and database backup. |

## Internship Project

**Problem:** an unexpected machine failure causes downtime, repair cost and safety risk. Can sensor readings give a warning 24 hours earlier?

**Data:** 10,000 hourly records of temperature, vibration and voltage, with only 15 failures (0.15%).

**Approach**
1. Exploratory data analysis of the sensor readings.
2. Features: the three sensors, 12-hour rolling temperature mean and 12-hour rolling vibration standard deviation.
3. Target: failure state 24 hours ahead (`shift(-24)`, valid for hourly data).
4. Chronological split: 6,377 train, 1,595 validation, 1,993 test rows. A random split would let the model learn from the future.
5. Random Forest (300 trees, `min_samples_leaf=2`, `class_weight="balanced"`, `random_state=42`).
6. Decision threshold tuned on validation data (0.273).

**Test results**

| Precision | Recall | F1 | PR-AUC |
|---|---|---|---|
| 0.40 | 0.67 | 0.50 | 0.497 |

| | Predicted normal | Predicted failure |
|---|---|---|
| **Actual normal** | 1,987 | 3 |
| **Actual failure** | 1 | 2 |

The model caught 2 of 3 failure cases. Accuracy is not used to judge it: always predicting "normal" scores about 99.85% and catches nothing. With so few failures, these scores are very uncertain. Details are in `docs/NOTEBOOK_COMPARISON.md`.

## Machine Learning Models

| Model | Purpose |
|---|---|
| Original Random Forest | Reproduces the internship notebook. |
| Enhanced Random Forest | Timestamp-based "failure within the next 24 hours" target, past-only features, 24-hour gaps between time splits. |
| Logistic Regression | Simple baseline for comparison. |
| Isolation Forest | Flags unusual readings. An anomaly is **not** a confirmed failure. |

**How the enhanced pipeline works:** the data is validated and cleaned, features are built from past readings only, the rows are split by time, models are trained and compared on validation data, and the final scores are measured on the latest period. If a dataset has no failure labels, or too few failures, the app shows anomaly detection only and explains why a failure model is not trained.

**Reading the output:** a risk score is a ranking signal, not a calibrated probability and not a guarantee. Always have a qualified engineer verify any concern.

## Architecture

```mermaid
flowchart TD
    A["CSV / Excel upload<br/>Manual reading<br/>Simulated machines"] --> B["Flask routes<br/>Pages and REST API"]
    B --> C["Validation<br/>File type, size, columns, timestamps"]
    C --> D["Services<br/>Upload, records, simulation, insights"]
    D --> E["Data cleaning and<br/>feature engineering"]
    E --> F["ML models<br/>Random Forest<br/>Logistic Regression<br/>Isolation Forest"]
    D --> G[("SQLite<br/>machines, readings, alerts,<br/>maintenance, predictions")]
    F --> G
    G --> H["Dashboard · Alerts · Maintenance"]
    G --> I["PDF and CSV reports"]
```

**Request flow:** the browser calls a Flask route, the input is validated, a service does the work, ML code runs when needed, results are saved in SQLite, and the pages and reports read them back.

## Screenshots

### Overview
![Overview](docs/screenshots/1-overview.png)

### Data Studio
![Data Studio](docs/screenshots/2-data-studio.png)

### Machine Centre
![Machine Centre](docs/screenshots/3-machine-centre.png)

### Live Monitoring
![Live Monitoring](docs/screenshots/4-live-monitoring.png)

### AI Lab
![AI Lab](docs/screenshots/5-ai-lab.png)

### Operations
![Operations](docs/screenshots/6-operations.png)

### Reports
![Reports](docs/screenshots/7-reports.png)

### Documentation & System
![Documentation](docs/screenshots/8-documentation.png)

### Mobile View
![Mobile](docs/screenshots/9-mobile-overview.png)

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.10+, Flask 3 |
| Database | SQLite (`database/overheat.db`, created automatically) |
| Frontend | HTML, CSS, vanilla JavaScript, Chart.js |
| Data and ML | Pandas, NumPy, scikit-learn 1.7.2 |
| Reports | ReportLab (PDF), OpenPyXL (Excel input) |
| Testing | pytest |

## Installation

**Requirements:** Python 3.10 or newer (download from [python.org](https://www.python.org/downloads/) and tick "Add python.exe to PATH" on Windows) and Git.

**1. Clone the repository**
```bash
git clone https://github.com/muzamilsyed76/over-heat-intelligence-ai.git
cd over-heat-intelligence-ai
```

**2. Create and activate a virtual environment**
```bash
python -m venv venv
venv\Scripts\activate            # Windows
source venv/bin/activate         # Linux / macOS
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Configure (optional)**
The defaults work without any setup. To change the port or database location, set the variables below. See `.env.example`.

**5. Initialise the database (optional)**
The database is created automatically on first start. To create it in advance:
```bash
python scripts/init_db.py
```

**6. Run the app**
```bash
python app.py
```
Open http://127.0.0.1:5000. No sign-up is needed.

**Windows shortcut:** run `setup.bat` once, then `run.bat`.

**First try:** open Data Studio and upload `data/sample/synthetic_demo.csv`, or open AI Lab and run the internship model on the bundled dataset.

### Configuration

| Variable | Purpose | Default |
|---|---|---|
| `OVERHEAT_PORT` | Server port | `5000` |
| `OVERHEAT_DB` | Database file location | `database/overheat.db` |

The app reads these as environment variables, not from a `.env` file. In PowerShell: `$env:OVERHEAT_PORT=5001; python app.py`

### Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognised | Reinstall Python and tick "Add python.exe to PATH" |
| Port 5000 is already in use | Set `OVERHEAT_PORT` to another number, such as 5001 |
| Package installation fails | Check your internet connection and run `pip install -r requirements.txt` again |
| Page does not open | Keep the terminal window open while using the app |
| Error details | See the terminal and `logs/overheat.log` |

## Data Format

| Column | Required | Meaning |
|---|---|---|
| `Timestamp` | Yes | Time of the reading |
| `Sensor_Temp_C` | Yes | Temperature (°C) |
| `Sensor_Vibration_mm` | Yes | Vibration (mm) |
| `Sensor_Voltage_V` | Yes | Voltage (V) |
| `Machine_ID` | No | Machine identifier |
| `Catastrophic_Failure` | No | 0 or 1, needed for failure models |

Upload limit: 5 MB and 50,000 rows. Other column names can be matched in the mapping step. `data/sample/synthetic_demo.csv` is synthetic and made for testing the software only.

## Testing

```bash
python -m pytest
```

The automated tests cover:
- Page loading and health check
- CSV and Excel upload, invalid and empty files, column mapping
- Manual readings
- Original and enhanced model results
- Anomaly detection, and datasets with no or too few failure labels
- Alerts, maintenance records and database persistence
- PDF and CSV report generation

See `docs/TESTING_REPORT.md` for the results of the last full run.

## Project Structure

```text
over-heat-intelligence-ai/
├── app.py              # Starts the local server
├── config.py           # Settings
├── app/
│   ├── routes/         # Pages and REST API
│   ├── services/       # Uploads, records, simulation, insights
│   ├── ml/             # original.py and pipeline.py
│   ├── database/       # SQLite, migrations, backup
│   ├── reports/        # PDF builder
│   ├── validation/     # Input checks
│   └── utils/          # Security
├── templates/          # One template per page
├── static/             # CSS, JavaScript, Chart.js
├── scripts/            # init, train, backup, restore
├── data/               # Datasets
├── tests/
└── docs/               # Reports and screenshots
```

## Database Tables
`machines` · `profiles` · `readings` · `analyses` · `predictions` · `anomalies` · `model_runs` · `simulations` · `events` · `alerts` · `maintenance` · `reports`

## Pages

| URL | Page |
|---|---|
| `/` | Overview |
| `/data-studio` | Data Studio |
| `/machines` | Machine Centre |
| `/live` | Live Monitoring |
| `/ai-lab` | AI Lab |
| `/operations` | Alerts and maintenance |
| `/reports` | Reports |
| `/documentation` | Documentation and system status |

## Main API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/preview` | Preview a file and suggest column mapping |
| POST | `/api/analyze` | Analyse a dataset |
| POST | `/api/clean` | Download cleaned data |
| POST | `/api/manual` | Check a manual reading |
| GET/POST | `/api/models/original` | Internship model details and run |
| GET | `/api/overview` | Overview figures |
| GET | `/api/fleet` | Machine fleet |
| GET/POST | `/api/profiles` | Machine profiles |
| POST | `/api/simulate` | Generate a simulated reading |
| POST | `/api/alerts/<id>` | Acknowledge or resolve an alert |
| POST | `/api/maintenance` | Add a maintenance record |
| GET | `/reports/<kind>.pdf` | Download a PDF report |
| GET | `/export/<kind>.csv` | Export records |
| GET | `/api/health` | System health |

Errors are returned as JSON: `{"error": "message"}`.

## Security
File type and size checks, request rate limiting, cross-site request blocking, trusted host check and security headers. Uploaded files are not kept. On the public demo, database backup and restore are disabled. The app has not had an independent security review.

## Known Limitations
- Only 15 real failures, so predictions are not dependable for real equipment.
- Live monitoring is simulated; there is no IoT connection.
- What-if and manual checks compare thresholds; the assistant matches keywords.
- No login. Built for one user on one computer; the public demo shares its data between visitors.
- SQLite is the only supported database.

## Roadmap
- More labelled failure data
- Real sensor integration
- User accounts and PostgreSQL support
- Independent security review

## Disclaimer
This project is for educational and portfolio purposes. It is not a certified industrial safety system.

## License
Released under the [MIT License](LICENSE).

## Author
**Muzamil Syed** — B.Sc. Information Technology, Mumbai · [github.com/muzamilsyed76](https://github.com/muzamilsyed76)
