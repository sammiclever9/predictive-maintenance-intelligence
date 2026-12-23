# Bearing Replay | Power BI Desktop project

Can a vibration rule flag a bearing for inspection before the end of a test? This two-page, interactive Power BI report compares an RMS vibration rule with Isolation Forest on the **same** chronological replay of IMS Set 2. A warning means “look closer,” not “failure is imminent.”

![Recorded score trajectory and episode counts for four bearings](dashboard.png)

*Native Power BI Desktop findings-page export, rendered to PNG from PDF. A separate [data-rendered design preview](preview.png) is retained for reproducibility.*

![Power BI Desktop signal explorer with all bearings and phases](signal-explorer.png)

*Native Power BI Desktop signal-explorer export, both slicers cleared.*

## Open and explore

1. Download and extract the entire repository (or clone it). Keep **BearingReplay.pbip**, **BearingReplay.Report** and **BearingReplay.SemanticModel** together in this folder. A single file downloaded from GitHub's viewer is not sufficient.
2. In a current **Power BI Desktop for Windows**, open **BearingReplay.pbip**. If your version gates the Power BI project or enhanced report format behind preview features, enable those settings and restart Desktop.
3. Select **Home → Refresh**. The semantic model contains the small, compressed table of *derived results* inside its Power Query import partition. No network source, NASA credentials, server, local absolute path or gateway is required; the repository intentionally excludes Desktop's private model cache.
4. **01 | Inspection findings** compares B1's first confirmed flags and episode counts by bearing. The lead cards are full-run B1 metrics; they do not recompute time-to-fault from a selection.
5. **02 | Signal explorer** lets you choose a bearing and phase. Select **B4** and **Evaluation** to inspect the companion with the most RMS review episodes (3 vs. 2 for Isolation Forest). The 1.0 line is the review threshold; a single crossing is not a confirmed episode. When multiple bearings are selected, each detector curve is the maximum at each timestamp, not the trajectory of a single bearing.

The PNG in the README is not interactive; the local report is. No Power BI Service workspace, public embed, or scheduled refresh has been created.

## Findings and scope

| Frozen evaluation metric | RMS | Isolation Forest |
|---|---:|---:|
| B1 first review flag, source clock | Feb 16, 12:02:39 | Feb 16, 14:02:39 |
| Flag to last raw acquisition | 66 h 20 min | 64 h 20 min |
| Episodes on B1 / companions | 1 / 5 | 2 / 4 |
| All episodes | 6 | 6 |
| Companion bearings with a flag | 3 of 3 | 3 of 3 |

The experiment took place in February 2004. B1 had a documented endpoint outer-race defect. Other bearings on the same shaft were not verified healthy. These flags measure review workload, **not** a verified false-positive rate. The endpoint is the **final raw acquisition** (Feb 19 at 06:22:39), 20 minutes later than the last retained hourly snapshot; neither is a labeled fault-onset time. No independent run, production validation, fault probabilities, remaining-useful-life or avoided-cost estimates.

## Model and reproducibility

- **Source:** [published scored replay](../outputs/studio.json), from the [IMS Bearing Data Set on NASA](https://data.nasa.gov/dataset/ims-bearings), J. Lee, H. Qiu, G. Yu, J. Lin and Rexnord Technical Services (2007), University of Cincinnati. Only CleverStreams' derived scores/episode flags are packaged, not donor waveforms or the source PDF.
- **Grain:** one row per bearing and retained timestamp, 4 × 165 = 660 rows with 1,320 normalized scores. Per bearing, 48 reference and 48 calibration snapshots precede 69 evaluation snapshots. The early segment is an assumed reference, not verified healthy. No new training or recalibration takes place in Power BI.
- **Policy:** for each method, the third consecutive qualifying evaluation score (≥1.0) confirms an episode; a gap greater than 1.5 hours resets the streak. All counts use the source policy. A filtering change explores these fixed results; it does not rerun the detector.
- **Implementation:** source-controlled PBIP + PBIR visual definitions, one TMDL Import table with explicit DAX measures, and a registered report theme. The portable M partition decodes a frozen gzip-compressed JSON snapshot. Refresh reloads that embedded snapshot; it does not fetch newer repository data.
- **Checks:** run `python powerbi/check_snapshot.py` from the repository root. It verifies the embedded records and every score against the published replay, independently reconstructs all confirmed episode starts, checks both lead intervals and checks report-field bindings. In Desktop, use [checks.dax](checks.dax) to check the measures after refresh.
- **Verification boundary:** project/report/visual JSON was checked against Microsoft schemas, and the figures and underlying records were checked offline. **Windows Desktop check (December 23, 2026):** the pre-opened matching report refreshed all 660 records, rendered both pages and the expected headline time intervals. Selecting B4 changed record counts from 660 to 165 and evaluation counts from 276 to 69; clearing the selection restored both. Both pages exported as native PDF. The existing copy was visually and numerically reconciled, but exact-commit Desktop loading was not separately attested. The separate DAX Query View acceptance queries were not executed. This remains editable PBIP source, not a PBIX binary.

[Report folder format](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) · [Semantic model format](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset) · [Model and evidence notes](../docs/model-card.md)
