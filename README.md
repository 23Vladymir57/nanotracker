# nanotracker

**Minimal ML experiment tracker — zero dependencies, interactive HTML reports.**

Designed for HPC clusters where MLflow / TensorBoard are unavailable or incompatible.
Works with any Python ≥ 3.8 (stdlib only). Reports use Plotly via CDN.

---

## Installation

```bash
pip install nanotracker
# or directly from source
pip install git+https://github.com/23Vladymir57/nanotracker.git
```

---

## Quick start

```python
from nanotracker import Tracker

t = Tracker("my_experiment", "run_lr1e3", base_dir="./tracking")
t.log_params({"lr": 1e-3, "epochs": 50, "batch_size": 256})

for epoch in range(1, 51):
    train_loss = ...
    val_loss   = ...
    t.log_metrics({"train_loss": train_loss, "val_loss": val_loss}, step=epoch)

t.finish()
```

Files written to `./tracking/my_experiment/run_lr1e3/`:
- `params.json` — hyperparameters
- `metrics.jsonl` — one JSON line per step
- `status.json` — `running` / `finished` / `failed`

---

## Generate an HTML report

```bash
python -m nanotracker --tracking_dir ./tracking --out report.html
```

Or from Python:

```python
from nanotracker import generate_report
generate_report("./tracking", "report.html", title="My project")
```

The report includes:
- Interactive Plotly loss curves (log Y-axis, unified hover)
- Toggle buttons: *losses only* vs *all metrics*
- Hyperparameter table per experiment

---

## Use on an HPC cluster (no internet UI)

```bash
# On cluster: train and track
python train.py --tracking_dir /scratch/me/project/tracking

# Locally: rsync + generate report
rsync -av cluster:/scratch/me/project/tracking/ ./tracking/
python -m nanotracker --tracking_dir ./tracking --out report.html
xdg-open report.html
```

---

## API

```python
Tracker(experiment, run_name, base_dir="./tracking")
    .log_params(dict)
    .log_metrics(dict, step=int)
    .finish()
    .fail()

load_runs(base_dir) -> dict[experiment, list[run_dict]]

build_html(tracking_dir, title="Training runs") -> str
generate_report(tracking_dir, out_path, title="Training runs")
```

---

## License

MIT
