# Packaging Estimator

Streamlit workspace for quoting custom printed packaging: printed boxes, multi-component rigid boxes, foam inserts, shipping and administrator rate management.

## Local setup

Python 3.11 recommended.

```bash
python -m pip install -r requirements.txt
streamlit run App.py
```

Set MONGODB_URI as an environment variable or in the untracked local .streamlit/secrets.toml file. The existing Estimation/email_password collection and role lookup are retained. Rotate the previously exposed database credential: removing it from active source does not remove Git history. The legacy plaintext password schema requires a separate security migration.

## Workflow

- Printed boxes: enter customer, stock/GSM, flat sheet and print dimensions, up count, quantity, printing and lamination, optional finishing/corrugation/PVC, assembly costs and markup.
- Rigid boxes: add individual components with equal finished-box quantity; remove the last component or start a fresh quote. The last submitted markup is applied once to combined costs.
- Shipping and foam are separate estimates, not automatically added to box totals.
- Rate management is admin-only. Rate edits are written to local CSV files; persistent deployment storage is required. Existing calculated results retain their original submitted costs.
- Estimates are session-scoped and can be exported to CSV; no permanent quote database is added.

## Pricing compatibility

Original pricing functions and rate CSVs are retained. Miscellaneous costs were not included by the original calculator; the redesign offers an explicit opt-in. Rigid totals now sum named cost lines instead of positional columns. The legacy 25x36 machine selector maps to the existing 20x29 rate row when 25x36 is absent; confirm this mapping with production. Quantities outside the original 39,719 tier limit are blocked rather than returning zero production charges. Existing stock, wastage, finishing, corrugation, PVC and shipping formulas require manufacturing sign-off. Foam thickness choices follow the actual table; zero-price stock requires a confirmed rate. Binding and custom work are unused legacy template rows with no original calculation.

## Checks

After installing requirements:
```bash
python -m compileall App.py box_pricing.py box_ui.py ui_common.py pages
python -m unittest discover -s tests
```
