# Dashboard validation

The full warehouse was used for a Streamlit `AppTest` render after the latest schema fix. The app produced four tabs with no exceptions and nine KPI metrics, including the expected October 2026 PAR and digital metrics. It showed the explicit warning for the BR0101 / 2025-06 incomplete transaction feed. State, branch and product filter reruns were exercised in the earlier full-scale UI validation. The current run confirmed all tabs and the warning against the rebuilt database. The dashboard queries SQLite mart tables/views.

The `screenshots/` assets are offline view exports generated from the dashboard's SQLite KPI views. They cover portfolio health, collection efficiency by state/branch, repayment vintages and digital collection growth. Launch the interactive app with `streamlit run dashboard/app.py` after the reproducible build.

The pipeline now builds a sidecar database and atomically publishes it after a successful transformation run, so an open dashboard does not see a partially rebuilt or empty database.
