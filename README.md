# Predictive Maintenance Intelligence
**CleverStreams LLC · Manufacturing & operations · Historical laboratory demonstration**

Can vibration changes help prioritize inspection, and how much additional alert traffic do they create? We replay **one** real University of Cincinnati IMS bearing experiment hosted by NASA, comparing a transparent amplitude threshold with a multifeature Isolation Forest. This is not a client deployment, a remaining-useful-life model, or a calibrated probability of failure.

## Explore online (no installation needed)

**[Visit the live Intelligence Hub](https://cleverstreams.knitcinch256.chatgpt.site/predictive-maintenance.html) · [Open the interactive Launch Studio](https://cleverstreams.knitcinch256.chatgpt.site/predictive-maintenance-studio.html)**

These public demos open directly in a web browser. No Power BI Desktop, Python, or local server is required.

## Power BI interactive report

![Bearing replay: B1 warning lead and review episodes by bearing](powerbi/dashboard.png)

*Native Power BI Desktop report export, rendered to PNG from Power BI's PDF output. All slicers cleared. The image is static; open the PBIP for interaction.*

**[Open the Power BI project and instructions](powerbi/)** — download or clone the entire repository, open `powerbi/BearingReplay.pbip` in Power BI Desktop for Windows, then refresh the embedded snapshot. Compare the two detectors and explore bearing/phase slicers. Offline source checks passed. On Windows, the opened report refreshed 660 records, matched both B1 alert lead times, and selecting B4 changed observations from 660 to 165 and evaluation observations from 276 to 69. The pre-opened copy and exported canvas matched the repository design and figures; exact-commit native loading was not separately attested.

[View the second Power BI page: Signal Explorer](powerbi/signal-explorer.png).

## What happened on Set 2?
984 original four-channel files → earliest reading in each clock-hour → 165 snapshots × 4 bearings = **660 derived records**. Per bearing: 48 early reference observations, 48 calibration observations, 69 later observations for chronological evaluation (276 evaluation records). **No independent experimental holdout.**

| Frozen default policy | First alert on B1 (source clock) | Time before last acquisition | Companion episodes | All episodes |
|---|---|---:|---:|---:|
| RMS-only | 2004-02-16 12:02:39 | 66 h 20 min | 5 | 6 |
| Isolation Forest | 2004-02-16 14:02:39 | 64 h 20 min | 4 | 6 |

B1 was the bearing with a documented outer-race fault at the experiment endpoint. RMS signaled two hours earlier, at the **first possible** evaluation alert; the multifeature method produced one fewer companion episode but one more episode on B1. Both flagged all three companions and generated six total episodes. The companions share the rig and are not verified healthy. Neither method demonstrated superior diagnostic accuracy or generalized performance. The final acquisition was Feb 19 at 06:22:39. Lead to that recording boundary is not known time before fault onset, avoided downtime, or measurable savings.

## Reproduce
Use Python 3.12 and a clean virtual environment:
```bash
python -m venv .venv
# Activate your virtual environment (source .venv/bin/activate on macOS/Linux)
python -m pip install -r requirements.txt
python run.py
python -m unittest discover -s tests -v
```
Local replay starts from the credited compact feature table, with no raw data or network required. To rebuild the original features on Linux, install native libarchive with RAR support, then run:
```bash
python -m src.download
python -m src.features
python run.py
python -m unittest discover -s tests -v
```
Source checksums are pinned. The repository does not redistribute the raw archive.

## Optional: Run the Hub and Launch Studio locally (developers)

From the repository root, start `python -m http.server 8000 --bind 127.0.0.1`, then open `http://127.0.0.1:8000/web/predictive-maintenance.html` (Hub) or `http://127.0.0.1:8000/web/predictive-maintenance-studio.html` (Studio). These addresses work only on the computer running that server; for public access, use the live links above.

## Explore the evidence
[Data card](docs/data-card.md) · [Model card](docs/model-card.md) · [Engineering](docs/engineering.md) · [Computed evaluation](outputs/evaluation.json) · [Studio replay](outputs/studio.json)

**Credit:** J. Lee, H. Qiu, G. Yu, J. Lin and Rexnord Technical Services (2007), IMS, University of Cincinnati, *Bearing Data Set*. Hosted by the [NASA Prognostics Data Repository](https://data.nasa.gov/dataset/ims-bearings). Only original derived summaries, code and evaluation are distributed, not donor waveforms or the source PDF. No affiliation or endorsement.
