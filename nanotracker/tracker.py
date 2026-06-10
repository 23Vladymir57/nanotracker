"""
Tracker minimaliste pour suivre les métriques d'entraînement ML.
Zéro dépendance (stdlib uniquement) — compatible Python 3.8+.

Structure sur disque :
    tracking/
      {experiment}/
        {run_name}/
          params.json      ← hyperparamètres (écrit une fois au démarrage)
          metrics.jsonl    ← une ligne JSON par step
          status.json      ← running / finished / failed
"""

import json
import time
from pathlib import Path


class Tracker:
    """
    Suit les métriques d'un run d'entraînement sur disque.

    Usage :
        t = Tracker("mon_experience", "run_lr1e3", base_dir="./tracking")
        t.log_params({"lr": 1e-3, "epochs": 50})
        for epoch in range(50):
            t.log_metrics({"train_loss": 0.05, "val_loss": 0.07}, step=epoch + 1)
        t.finish()
    """

    def __init__(self, experiment: str, run_name: str, base_dir: str = "./tracking"):
        self.run_dir = Path(base_dir) / experiment / run_name
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self._metrics_path = self.run_dir / "metrics.jsonl"
        self._params_path  = self.run_dir / "params.json"
        self._status_path  = self.run_dir / "status.json"
        self._write_status("running")
        print(f"[Tracker] {experiment}/{run_name} → {self.run_dir}")

    def log_params(self, params: dict):
        """Sauvegarde les hyperparamètres (appelé une fois au démarrage)."""
        with open(self._params_path, "w") as f:
            json.dump(params, f, indent=2, default=str)

    def log_metrics(self, metrics: dict, step: int):
        """Ajoute une ligne de métriques pour le step donné."""
        row = {"step": step, "ts": time.time(), **metrics}
        with open(self._metrics_path, "a") as f:
            f.write(json.dumps(row, default=str) + "\n")
        self._write_status("running")

    def finish(self):
        """Marque le run comme terminé."""
        self._write_status("finished")

    def fail(self):
        """Marque le run comme échoué (appeler dans un bloc except)."""
        self._write_status("failed")

    def _write_status(self, status: str):
        with open(self._status_path, "w") as f:
            json.dump({"status": status, "updated_at": time.time()}, f)


def load_runs(base_dir: str) -> dict:
    """
    Charge tous les runs depuis base_dir.

    Retourne :
        { experiment_name: [ {name, params, metrics, status}, ... ] }
    """
    base = Path(base_dir)
    result = {}
    if not base.exists():
        return result

    for exp_dir in sorted(base.iterdir()):
        if not exp_dir.is_dir():
            continue
        runs = []
        for run_dir in sorted(exp_dir.iterdir()):
            if not run_dir.is_dir():
                continue
            run = {"name": run_dir.name, "params": {}, "metrics": [], "status": "unknown"}

            p = run_dir / "params.json"
            if p.exists():
                with open(p) as f:
                    run["params"] = json.load(f)

            s = run_dir / "status.json"
            if s.exists():
                with open(s) as f:
                    run["status"] = json.load(f).get("status", "unknown")

            m = run_dir / "metrics.jsonl"
            if m.exists():
                with open(m) as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            run["metrics"].append(json.loads(line))

            runs.append(run)

        if runs:
            result[exp_dir.name] = runs

    return result
