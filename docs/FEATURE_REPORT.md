# Feature report

| Section | Implemented |
|---|---|
| Overview | Intro, KPIs, health share and distribution, sensor summary, 3 trend charts, recent events, predictions, analyses and maintenance, machine/date/source filters, clear, refresh, last updated |
| Data Studio | CSV/XLSX upload, drag and drop, column mapping, preview, size and rows, quality problems with explanations, quality score, cleaned download, mean/median/std/min/max, correlation heatmap, IQR outliers, histograms, time series, history |
| Machine Centre | Fleet table with search, profiles with location, details, paged reading history, alerts, maintenance, comparison of up to six machines |
| Live Monitoring | Start, pause, resume, stop, reset, speed, three simulated machines, live charts, status, saved events and run history, alerts |
| AI Lab | Original model, enhanced model (Random Forest, Logistic Regression), Isolation Forest with score, timeline, explanation and history, manual check, what-if, keyword assistant, feature importance, prediction history |
| Operations | Alert filters, acknowledge, resolve, notes, CSV; maintenance with priority, completion, upcoming, overdue, month calendar |
| Reports | Full, quality, health, prediction, anomaly, maintenance and simulation: preview, PDF, CSV exports |
| Documentation & System | Overview, architecture, methodology, data dictionary, installation, user guide, API, limitations, privacy, live system checks |

## Folder layout
```
over-heat-intelligence-ai/
  .env.example
  .gitignore
  README.md
  app.py
  config.py
  requirements.txt
  run.bat
  setup.bat
  app/
    __init__.py
    database/
      __init__.py
      backup.py
      db.py
      migrations.py
    ml/
      __init__.py
      original.py
      pipeline.py
    reports/
      __init__.py
      builder.py
    routes/
      __init__.py
      analysis.py
      core.py
      insights.py
      machines.py
      operations.py
      system.py
    services/
      __init__.py
      insights.py
      records.py
      simulation.py
      uploads.py
    utils/
      __init__.py
      security.py
    validation/
      __init__.py
      inputs.py
  data/
    original/
      iot_sensor_telemetry.csv
    sample/
      synthetic_demo.csv
  database/
    .gitkeep
  docs/
    FEATURE_REPORT.md
    KNOWN_LIMITATIONS.md
    NOTEBOOK_COMPARISON.md
    TESTING_REPORT.md
  scripts/
    backup.py
    init_db.py
    restore.py
    train_model.py
  static/
    css/
      app.css
    images/
      logo.svg
    js/
      ai_lab.js
      common.js
      data_studio.js
      documentation.js
      live_monitoring.js
      machine_centre.js
      operations.js
      overview.js
      reports.js
    vendor/
      CHARTJS_LICENSE.md
      chart.umd.js
  templates/
    ai_lab.html
    base.html
    data_studio.html
    documentation.html
    live_monitoring.html
    machine_centre.html
    operations.html
    overview.html
    reports.html
    components/
      macros.html
      sidebar.html
  tests/
    conftest.py
    test_app.py
    test_foundation.py
    test_models.py
```
