# Over Heat Intelligence AI — Predictive Maintenance Platform

A full-stack Flask web application that analyses industrial sensor data, warns of possible machine failure 24 hours ahead, detects unusual readings and manages alerts and maintenance. Developed from **Project Overheat**, a Data Science internship project at Internship Studio.

*Intelligent Industrial Monitoring. Predictive Insights. Smarter Maintenance.*

**Live demo:** https://over-heat-intelligence-ai.onrender.com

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
4. Chronological split: 6,377 train, 1,595 validation, 1,993 test rows.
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

The model caught 2 of 3 failure cases. Accuracy is not used to judge it: always predicting "normal" scores about 99.85% and catches nothing. With so few failures, these scores are very uncertain.

## Machine Learning Models

| Model | Purpose |
|---|---|
| Original Random Forest | Reproduces the internship notebook. |
| Enhanced Random Forest | Timestamp-based 24-hour target, past-only features, 24-hour gaps between time splits. |
| Logistic Regression | Simple baseline for comparison. |
| Isolation Forest | Flags unusual readings. An anomaly is not a confirmed failure. |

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

## Quick Start

Requirements: Python 3.10 or newer.

```bash
# 1. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate            # Windows
source venv/bin/activate         # Linux / macOS

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python app.py
```

Open http://127.0.0.1:5000. No sign-up is needed. On Windows you can also run `setup.bat` once, then `run.bat`.

**Try it:** open Data Studio and upload `data/sample/synthetic_demo.csv`.

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `OVERHEAT_PORT` | Server port | `5000` |
| `OVERHEAT_DB` | Database file location | `database/overheat.db` |

## Data Format

| Column | Required | Meaning |
|---|---|---|
| `Timestamp` | Yes | Time of the reading |
| `Sensor_Temp_C` | Yes | Temperature (°C) |
| `Sensor_Vibration_mm` | Yes | Vibration (mm) |
| `Sensor_Voltage_V` | Yes | Voltage (V) |
| `Machine_ID` | No | Machine identifier |
| `Catastrophic_Failure` | No | 0 or 1, needed for failure models |

Upload limit: 5 MB and 50,000 rows.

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

## Security
File type and size checks, request rate limiting, cross-site request blocking, trusted host check and security headers. Uploaded files are not kept.

## Known Limitations
- Only 15 real failures, so predictions are not dependable for real equipment.
- Live monitoring is simulated; there is no IoT connection.
- What-if and manual checks compare thresholds; the assistant matches keywords.
- No login; designed for one user on one computer.
- The Windows batch scripts have not been tested.

## Roadmap
- More labelled failure data
- Real sensor integration
- User accounts and PostgreSQL support
- Independent security review

## Disclaimer
This project is for educational and portfolio purposes. It is not a certified industrial safety system.

## Author
**Muzamil Syed** — B.Sc. Information Technology, Mumbai · [github.com/muzamilsyed76](https://github.com/muzamilsyed76)
