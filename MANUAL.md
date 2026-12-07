# Portfolio Manual & Guidelines

A step-by-step guide to **publishing**, **running**, **using**, **updating** and **presenting** this portfolio.
It is also shown on the website under the **Guide** tab.

| Part | What it covers | When you need it |
|---|---|---|
| [A](#part-a-publish-the-portfolio-on-github) | Publish the portfolio on GitHub | Once, before you send the link |
| [B](#part-b-run-it-on-your-own-laptop) | Run it on your laptop | Before any change, and before the interview |
| [C](#part-c-how-to-use-each-dashboard-tab) | How to use each dashboard tab | To understand and demo it |
| [D](#part-d-how-to-update-the-portfolio) | How to update the content | When you change metrics, units, dates or text |
| [E](#part-e-interview-guide) | Interview guide: demo script and Q&A | The day before the interview |
| [F](#part-f-data-confidentiality-guidelines) | Data confidentiality rules | Always |
| [G](#part-g-troubleshooting) | Troubleshooting | When something does not work |

---

## Part A: Publish the portfolio on GitHub

**Step A1: Create or sign in to your GitHub account.**
Go to github.com and sign in. Note your **username**: your site address will be `https://<username>.github.io/bi-portfolio/`.

**Step A2: Replace the placeholders.**
Open the unzipped `bi-portfolio` folder in VS Code (free). Press `Ctrl+Shift+H` (Replace in Files) and replace:

| Find | Replace with |
|---|---|
| `FarisiMdzain` | your GitHub username |
| `YOUR-LINKEDIN` | the handle at the end of your LinkedIn profile URL |

Click **Replace All**.

**Step A3: Check the abbreviations.**
Open `tools/glossary.py` and check the full names of the OD Dept/Units. **OMQI** has no expansion yet, so add its full name if you
want one. Then run `python tools/build_site_docs.py` so the Abbreviations tab updates (see Part B for running Python).

**Step A4: Create the repository.**
On GitHub, click **+ → New repository**. Settings:
- Repository name: `bi-portfolio`
- Visibility: **Public** (GitHub Pages is free for public repositories)
- Do **not** tick "Add a README" (the portfolio already has one)

Click **Create repository**.

**Step A5: Upload the files. Choose one route.**

*Route 1, no Git (easiest):* on the new empty repository page, click **uploading an existing file**.
Open the `bi-portfolio` folder, select **everything inside it** (not the folder itself), and drag it into the browser.
Wait until all files are listed, then click **Commit changes**.
Check that `README.md`, `docs/`, `projects/` and `.github/` are at the top level of the repository.

> If the `.github` folder does not upload (some browsers hide folders that start with a dot), create it on
> GitHub instead: **Add file → Create new file**, type `.github/workflows/ci.yml` as the name, and paste the
> contents of that file from your computer.

*Route 2, Git command line:* open a terminal inside the `bi-portfolio` folder and run:

```bash
git init -b main
git add .
git commit -m "BI portfolio: ISMS compliance, IAM access controls, refresh ops, OD budget"
git remote add origin https://github.com/<username>/bi-portfolio.git
git push -u origin main
```

**Step A6: Turn on GitHub Pages.**
In the repository: **Settings → Pages**. Under *Build and deployment* choose **Deploy from a branch**, Branch **main**,
folder **/docs**, then **Save**. After 1–2 minutes the site appears at `https://<username>.github.io/bi-portfolio/`.

**Step A7: Check that the automated build is green.**
Open the **Actions** tab. The workflow **build-and-reconcile** should show a green tick ✓. It rebuilds all data
and runs the reconciliation tests on every push. The badge at the top of the README shows the same status.

**Step A8: Make the repository easy to find.**
- On your GitHub profile, click **Customize your pins** and pin `bi-portfolio`.
- In the repository's **About** box (gear icon), add the website link and topics: `business-intelligence`,
  `iso27001`, `isms`, `iam`, `microstrategy`, `sql`, `python`, `dashboard`.

**Step A9: Add the link to your CV and LinkedIn.**
- CV header: `Portfolio: <username>.github.io/bi-portfolio`
- LinkedIn: **Featured → Add → Link**, using the website address.

**Step A10: Final check on a phone.**
Open the website on your phone and click every tab. Interviewers often open links on mobile.

---

## Part B: Run it on your own laptop

**Step B1: Install Python 3.10 or newer.**
Download it from python.org. On Windows, tick **"Add python.exe to PATH"** in the installer.
Check by typing `python --version` in a terminal.

**Step B2: Open a terminal in the portfolio folder.**
In File Explorer, open the `bi-portfolio` folder, click the address bar, type `cmd` and press Enter.

**Step B3: Build everything.**

```bash
python run_all.py
```

This runs, in order: generate synthetic data → data-quality gate → build SQL models → publish dashboard data and
reports → reconciliation tests. It takes about 5 seconds and needs **no extra installs**.
The last line should read `OK`.

**Step B4: Open the dashboards.**
Double-click `docs/index.html`. It opens in your browser from your own disk, so no internet or server is needed.

**Step B5: Read the generated reports** (they open in VS Code or on GitHub):

| Report | Location |
|---|---|
| ISMS Management Review pack | `projects/01-isms-compliance-mi/reports/` |
| IAM Access Controls MI pack | `projects/02-iam-access-controls-mi/reports/` |
| BI Refresh health report | `projects/03-bi-refresh-ops-monitor/reports/` |

---

## Part C: How to use each dashboard tab

**Things that work the same on every tab:**
- **Dept/Unit filter** (top right): filters the page to one OD Dept/Unit (GM-OD, OPERA, OSH, ICTD, CCU, EMDU, AMU, PMU, OMQI, STU).
- **Hover** over any bar or line to see exact values. With a keyboard, press **Tab** to reach a chart and use the **← →** keys on line charts.
- **Table** button on each chart: switches the chart to a data table, for exact numbers and accessibility.
- **◐ Theme**: switches between light and dark mode.
- **RAG:** 🟢 Green = on target · 🟠 Amber = within tolerance · 🔴 Red = off target. Each KPI tile prints its own thresholds.

### Tab 1: Overview
Your profile, the four projects, and a table that maps each requirement of the target role to where it is shown.

### Tab 2: ISMS Compliance (Project 01)
*Question it answers: is the ISMS performing, and is the reporting itself on time?*

| Visual | How to read it |
|---|---|
| 8 KPI tiles | ISMS scorecard: metrics on target, submissions by the 15th, overdue CAPA, CAPA closed on time, unauthorised changes, change success, awareness completion, routine activities on time |
| Security metrics by month | One row per metric (SM-01 to SM-08) and one column per month. The coloured dot is the RAG. A **dotted underline** means the owner submitted after the 15th |
| Reporting discipline | Two lines: share of metric submissions by the 15th, and share of routine ISMS activities done by their due date. Shows the improvement from July onwards |
| CAPA by Dept/Unit | Closed, overdue and open corrective actions per unit |
| Change requests by month | Standard, normal and emergency changes. Hover for success rate and unauthorised changes |
| IS awareness by Dept/Unit | Completion % of the awareness module (target 90%) |
| Overdue CAPA action list | What to escalate, oldest first |
| Metric governance log | Why SM-03 is replaced by a supplier-evaluation metric from Dec 2026 (SIRIM OFI on A.5.22) |
| Validation of owner submissions | The checks that run before consolidation |

### Tab 3: IAM Access Controls (Project 02)
*Question it answers: are access controls (A.5.15–A.5.18, A.8.2) working, and which accounts need action?*
KPIs: leaver access removed within 1 day, orphaned accounts, access-request SLA, recertification on time,
privileged access certified, SoD conflicts. The exception tables show **employee IDs only** (no names).

### Tab 4: BI Refresh Ops (Project 03)
*Question it answers: at 07:00, did every Intelligent Cube publish by 07:30 with correct data?*
Start with the **Alerts** table (P1 first). The **Cube health** table explains each alert: rows against the
14-day median (row drift), duration trend, and attempts. The **Manual upload gate** shows a bad file being rejected.

### Tab 5: OD Budget & Initiatives (Project 04)
*Question it answers: are OD initiatives committing and spending in line with plan?*
Budget vs committed (PO) vs paid per Dept/Unit, variance from planned progress, and the reconciliation of unmapped POs.

### Tab 6: Abbreviations
Every short form used in the portfolio, grouped by category and searchable. Type in the search box to filter.

### Tab 7: Guide
This manual.

---

## Part D: How to update the portfolio

Always follow the same cycle: **edit → `python run_all.py` → check `OK` → open `docs/index.html` → upload/push.**

**D1: Change the reporting date.**
Each project sets `AS_OF` at the top of its `src/` scripts (`generate_data.py`, `build_*.py`). Change all of them to the
same date. For ISMS, also set `LATEST_PERIOD` in `build_isms.py` to the latest month whose 15th deadline has passed.

**D2: Add or replace a security metric (ISMS).**
1. Open `projects/01-isms-compliance-mi/src/generate_data.py` and find `CATALOGUE`.
2. To **replace** a metric, do not delete it. Set `effective_to` on the old one and add the new one with `effective_from`
   (see SM-03 → SM-03R). This keeps history correct.
3. Add its monthly values in the `base` dictionary in the same file (start value and monthly step).
4. Add a line to `metric_change_log` in `build_isms.py` with the effective month, the change and the reason.
5. Update `projects/01-isms-compliance-mi/docs/metric_dictionary.md`.

**D3: Change a RAG threshold.**
Edit `THRESHOLDS` in the project's build script, and the same line in its `docs/metric_dictionary.md`. The two must match.

**D4: Add or rename a Dept/Unit.**
Update the unit lists in: `01-isms-compliance-mi/src/generate_data.py` (`UNITS`, `HEADCOUNT`), `01-isms-compliance-mi/sql/01_model.sql`
(`dim_unit`) and `03_dq_checks.sql` (DQ-08), `02-iam-access-controls-mi/src/generate_data.py` (`BUSINESS_UNITS`), and `tools/glossary.py`.

**D5: Add an abbreviation.**
Add one line to `TERMS` in `tools/glossary.py`, then run `python tools/build_site_docs.py`.

**D6: Edit this manual.**
Edit `MANUAL.md`, then run `python tools/build_site_docs.py` to regenerate the Guide tab. This step needs the `mistune` package:
`pip install mistune`.

**D7: Publish your changes.**
Web route: open the changed file on GitHub → pencil icon → paste → **Commit changes**, or drag the changed files into
**Add file → Upload files**. Git route: `git add . && git commit -m "Update ..." && git push`.
Then check that the **Actions** tab is green.

---

## Part E: Interview guide

**E1: The 5-minute demo (follow this order).**

1. **Overview tab, 30 seconds.** "I built this around the three parts of the role: IAM reporting, cube refresh operations
   and metrics governance. My edge is that I'm an ISO 27001 Lead Auditor who builds the reporting."
2. **ISMS Compliance tab, 90 seconds.** Point at the metrics heat table and the dotted underlines: "Metric owners submit by the 15th.
   I track both the security result *and* whether the reporting arrived on time." Then the governance log: "When SIRIM raised an OFI on supplier review,
   the metric set changed through a versioned catalogue, so history is not rewritten."
3. **IAM Access Controls tab, 90 seconds.** Leaver KPI and orphaned-account list: "14 accounts are still active after the person left.
   Seven are on Tier-1 systems such as ADAM and the Financing & Collection System, so those are escalated first.
   IDs only, no names, because of PII minimisation."
4. **BI Refresh Ops tab, 60 seconds.** The P1 row-drift alert: "The cube said SUCCESS but loaded 41% of its rows. Without this check, orphaned
   accounts would have looked like they disappeared. I treat that as a failure."
5. **Close, 30 seconds.** Open `tests/test_pipelines.py` on GitHub: "Every headline number is recalculated a second way. If the two disagree, the build fails."

**E2: Likely questions and how to answer them.**

| Question | Suggested answer |
|---|---|
| Have you used MicroStrategy? | Be honest: "Not in production yet. I've designed the schema objects, metrics and cubes for this portfolio (`semantic_layer.md`), and I've built the same pattern in Power BI and Power Query at work, so I can be productive in MSTR quickly." |
| What would you do if a cube refresh fails at 06:30? | Follow `runbook.md`: check the error code, hold the dashboard if it is a P1, fix the cause, re-publish, send the resolution notice, log the time to recover. |
| How do you make sure the numbers are right? | DQ gate before publish, one definition per metric, independent reconciliation tests, and row-count drift checks on each refresh. |
| What is an orphaned account and why does it matter? | Access that is still active after the person has left. It is an ISO 27001 A.5.18 failure and a common audit finding. |
| How do you handle late or wrong data from owners? | A single-source workbook with a deadline (the 15th), automatic validation (duplicates, out-of-range values, missing owner), quarantine and a resubmission request. Timeliness is reported as its own KPI. |
| Why is your data synthetic? | Confidentiality: I never publish employer data. The structure matches real work, and the values are generated by seeded scripts. |

**E3: What to prepare.**
- The website open on your laptop **and** your phone (in case of no screen-share).
- The ISMS Management Review pack open in a second tab.
- One real example from your current role, told without confidential details (e.g. how you moved ISMS reporting to a single monthly source).

---

## Part F: Data confidentiality guidelines

1. **Only synthetic data goes into this repository.** Never upload real ADAM exports, budget files, audit reports, CAPA registers or ISMS records.
2. **No people.** No staff names, superiors, auditors or consultants. Exception lists use generated IDs.
3. **No vendors or real PO numbers.** Use generic vendors ("Vendor A Sdn Bhd") and generated numbers.
4. **Unit codes and system names** (OD Dept/Unit codes, ADAM, e-ORI) are used because they help explain the context. If you are unsure whether
   your employer is comfortable with this, ask your superior, or rename them in `tools/glossary.py` and the generators.
5. **Keep the "Synthetic data" badges** on every page and the note at the bottom of the README.
6. **Never commit passwords or keys.** The MicroStrategy adapter reads credentials from environment variables only.

---

## Part G: Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognised | Reinstall Python and tick "Add to PATH", or use `py run_all.py` on Windows |
| A dashboard page is blank | Run `python run_all.py` first. The pages read `docs/data/*.js`, which the build creates |
| GitHub Pages shows 404 | Check Settings → Pages uses branch `main`, folder `/docs`. Wait 2 minutes and refresh |
| Actions tab shows a red ✗ | Open the failed run and read the last lines. Usually a reconciliation test caught a number that changed. Run `python run_all.py` locally to see the same message |
| Links point to `FarisiMdzain` | Repeat Step A2 |
| Guide tab did not update after editing `MANUAL.md` | Run `pip install mistune`, then `python tools/build_site_docs.py` |
| Upload limit on the GitHub website | Upload in two batches (e.g. `docs/` first, then the rest) |
