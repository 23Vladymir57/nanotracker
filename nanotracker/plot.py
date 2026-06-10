"""
Génère un rapport HTML interactif à partir des runs trackés.
Utilise Plotly via CDN — aucune dépendance Python requise.
"""

import json
from pathlib import Path

from .tracker import load_runs

COLORS = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
    "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
]

PLOTLY_CDN = "https://cdn.plot.ly/plotly-2.27.0.min.js"


def _get_metric_keys(runs):
    keys, seen = [], set()
    priority = ["train_loss", "val_loss", "lr", "epoch_time"]
    for r in runs:
        for row in r["metrics"]:
            for k in row:
                if k not in ("step", "ts") and k not in seen:
                    seen.add(k)
                    keys.append(k)
    ordered = [k for k in priority if k in seen]
    ordered += [k for k in keys if k not in ordered]
    return ordered


def _traces_for_experiment(runs):
    metric_keys = _get_metric_keys(runs)
    traces = []
    for i, run in enumerate(runs):
        color = COLORS[i % len(COLORS)]
        steps = [r["step"] for r in run["metrics"]]
        icon  = {"finished": "✓", "running": "⟳", "failed": "✗"}.get(run["status"], "?")
        label = f"{icon} {run['name']}"

        for key in metric_keys:
            values = [r.get(key) for r in run["metrics"]]
            if all(v is None for v in values):
                continue
            dash    = "dash" if key.startswith("val") else "solid"
            visible = True if key in ("train_loss", "val_loss") else "legendonly"
            traces.append({
                "x": steps,
                "y": values,
                "mode": "lines+markers",
                "name": f"{label} / {key}",
                "line": {"color": color, "dash": dash, "width": 2},
                "marker": {"size": 4},
                "visible": visible,
                "legendgroup": run["name"],
                "hovertemplate": (
                    f"<b>{run['name']}</b><br>{key}: %{{y:.5f}}"
                    "<br>epoch: %{x}<extra></extra>"
                ),
            })
    return traces, metric_keys


def _params_table_html(runs):
    if not runs:
        return ""
    all_keys, seen = [], set()
    for r in runs:
        for k in r["params"]:
            if k not in seen:
                seen.add(k)
                all_keys.append(k)

    rows = ""
    for r in runs:
        cells = "".join(f"<td>{r['params'].get(k, '—')}</td>" for k in all_keys)
        icon  = {"finished": "✅", "running": "🔄", "failed": "❌"}.get(r["status"], "❓")
        rows += f"<tr><td><b>{r['name']}</b> {icon}</td>{cells}</tr>\n"

    headers = "".join(f"<th>{k}</th>" for k in all_keys)
    return f"""
<div class="params-table">
  <table>
    <thead><tr><th>Run</th>{headers}</tr></thead>
    <tbody>{rows}</tbody>
  </table>
</div>"""


def build_html(tracking_dir: str, title: str = "Training runs") -> str:
    """
    Construit le rapport HTML complet à partir du dossier tracking.

    Args:
        tracking_dir: chemin vers le dossier de tracking.
        title: titre affiché en haut de la page.

    Returns:
        Chaîne HTML complète.
    """
    all_runs = load_runs(tracking_dir)
    if not all_runs:
        return f"<html><body><h2>Aucun run trouvé dans {tracking_dir}</h2></body></html>"

    sections, chart_scripts = [], []

    for exp_name, runs in all_runs.items():
        div_id = f"chart_{exp_name.replace(' ', '_')}"
        traces, _ = _traces_for_experiment(runs)
        params_html = _params_table_html(runs)

        layout = {
            "title": {"text": f"<b>{exp_name}</b>", "font": {"size": 18}},
            "xaxis": {"title": "Époque", "gridcolor": "#e0e0e0"},
            "yaxis": {"title": "Loss", "gridcolor": "#e0e0e0", "type": "log"},
            "plot_bgcolor": "#fafafa",
            "paper_bgcolor": "#ffffff",
            "legend": {"bgcolor": "#f0f0f0", "bordercolor": "#ccc", "borderwidth": 1},
            "hovermode": "x unified",
            "updatemenus": [{
                "type": "buttons",
                "direction": "left",
                "x": 0.01, "y": 1.12,
                "buttons": [
                    {"label": "Losses seulement", "method": "update",
                     "args": [{"visible": [
                         t["name"].split("/")[-1].strip() in ("train_loss", "val_loss")
                         for t in traces
                     ]}]},
                    {"label": "Tout afficher", "method": "update",
                     "args": [{"visible": True}]},
                ]
            }],
        }

        chart_scripts.append(f"""
  Plotly.newPlot('{div_id}',
    {json.dumps(traces, indent=2)},
    {json.dumps(layout, indent=2)},
    {{responsive: true, displayModeBar: true}}
  );""")

        n_epochs = max((len(r["metrics"]) for r in runs), default=0)
        n_runs   = len(runs)
        sections.append(f"""
<section>
  <h2>{exp_name} <span class="badge">{n_runs} run{'s' if n_runs > 1 else ''} · {n_epochs} epochs max</span></h2>
  {params_html}
  <div id="{div_id}" class="chart"></div>
</section>""")

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<script src="{PLOTLY_CDN}"></script>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 0; padding: 20px 40px; background: #f5f5f5; color: #222; }}
  h1   {{ color: #1a1a2e; border-bottom: 3px solid #4a90d9; padding-bottom: 8px; }}
  h2   {{ color: #1a1a2e; margin-top: 40px; }}
  .badge {{ font-size: 0.65em; background: #4a90d9; color: white; padding: 2px 8px;
            border-radius: 12px; vertical-align: middle; font-weight: normal; }}
  section {{ background: white; border-radius: 8px; padding: 24px; margin-bottom: 32px;
             box-shadow: 0 2px 8px rgba(0,0,0,0.08); }}
  .chart  {{ width: 100%; height: 520px; margin-top: 16px; }}
  .params-table {{ overflow-x: auto; margin-bottom: 8px; }}
  table   {{ border-collapse: collapse; font-size: 0.82em; width: 100%; }}
  th, td  {{ border: 1px solid #ddd; padding: 5px 10px; text-align: left; white-space: nowrap; }}
  thead   {{ background: #f0f4ff; font-weight: bold; }}
  tr:nth-child(even) {{ background: #fafafa; }}
  footer  {{ text-align: center; color: #888; font-size: 0.8em; margin-top: 32px; }}
</style>
</head>
<body>
<h1>{title}</h1>
<p style="color:#666">Dossier : <code>{tracking_dir}</code></p>
{''.join(sections)}
<footer>Généré par nanotracker · Plotly CDN</footer>
<script>
{''.join(chart_scripts)}
</script>
</body>
</html>"""


def generate_report(tracking_dir: str, out_path: str, title: str = "Training runs"):
    """
    Génère et écrit le rapport HTML sur disque.

    Args:
        tracking_dir: chemin vers le dossier de tracking.
        out_path: chemin du fichier HTML à écrire.
        title: titre de la page.
    """
    html = build_html(tracking_dir, title=title)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[nanotracker] Rapport généré : {out_path}")
