# 04 · OD Budget & Initiative Tracker

**Business question:** *Are the Operations Division's approved initiatives committing and spending in line with plan, and which ones need management attention?*

[Live dashboard](https://FarisiMdzain.github.io/bi-portfolio/budget.html)

![dashboard](../../docs/screenshots/budget.png)

## Background

This project is based on a dashboard I built for senior management in my current role. The original
uses Power BI and Power Query on procurement-system PO exports and a budget file. This version keeps
the **same design decisions** and rebuilds them in SQL + Python. It uses PUNB OD Dept/Unit codes
(OPERA, OSH, ICTD, CCU, EMDU, AMU, PMU, OMQI, STU) with **generic initiative names, generic vendors and synthetic figures**.

## Design decisions that carry over to any BI role

1. **Three sources, one rule: never hand-edit the export.** The PO-line export is loaded as-is.
   The PO → initiative mapping is a separate governed file. A new export can be dropped in and the model refreshes.
2. **Reconciliation before presentation.** POs in the export with no initiative mapping are listed
   and must be zero before the pack is signed off.
3. **RAG has a written rule.** Red = over-committed (PO value > budget) or more than 20 pp from
   planned progress. Amber = 10–20 pp. Management argues about actions, not definitions.
4. **Thresholds management asked for** become filters, e.g. PO value above or below RM300K.

| File | Purpose |
|---|---|
| `src/build.py` | Generates synthetic inputs, builds the model, publishes `docs/data/ops_budget.json` |
| `sql/budget_model.sql` | PO roll-up, initiative status with RAG, unmapped-PO reconciliation |

```bash
python src/build.py
```
