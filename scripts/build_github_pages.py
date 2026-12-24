"""Generate a static interactive GitHub Pages showcase in docs/index.html using real IPL 2026 data."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import plotly.express as px
import plotly.io as pio
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

from config import BASE_DIR, MODEL_METADATA_DIR, RANDOM_SEED
from database.repositories import get_dataset_summary, get_player_features_df, get_player_season_stats_df
from visualization.chart_theme import apply_sportiq_theme


def build_pages():
    docs_dir = BASE_DIR / "docs"
    docs_dir.mkdir(exist_ok=True)

    summary = get_dataset_summary()
    pss = get_player_season_stats_df()
    pf = get_player_features_df()

    # 1. Top Run Scorers
    top_runs = (
        pss.groupby("player_name", as_index=False)["runs"]
        .sum()
        .sort_values("runs", ascending=False)
        .head(10)
    )
    fig_runs = px.bar(top_runs, x="runs", y="player_name", orientation="h", text="runs", color_discrete_sequence=["#F58220"])
    fig_runs.update_yaxes(autorange="reversed")
    apply_sportiq_theme(fig_runs, "IPL 2026 — Top Run Scorers", height=380)

    # 2. Top Wicket Takers
    top_wkts = (
        pss.groupby("player_name", as_index=False)["wickets"]
        .sum()
        .sort_values("wickets", ascending=False)
        .head(10)
    )
    fig_wkts = px.bar(top_wkts, x="wickets", y="player_name", orientation="h", text="wickets", color_discrete_sequence=["#19398A"])
    fig_wkts.update_yaxes(autorange="reversed")
    apply_sportiq_theme(fig_wkts, "IPL 2026 — Top Wicket Takers", height=380)

    # 3. PCA + K-Means Player DNA
    dna_df = pf[pf["matches"] >= 5].dropna(subset=["batting_avg", "strike_rate"]).copy()
    feats = ["batting_avg", "strike_rate", "boundary_pct", "dot_ball_pct", "recent_form", "score_std"]
    X = StandardScaler().fit_transform(SimpleImputer(strategy="median").fit_transform(dna_df[feats]))
    coords = PCA(n_components=2, random_state=RANDOM_SEED).fit_transform(X)
    dna_df["PC1"], dna_df["PC2"] = coords[:, 0], coords[:, 1]
    dna_df["Cluster"] = [f"Archetype {c + 1}" for c in KMeans(n_clusters=4, n_init=10, random_state=RANDOM_SEED).fit_predict(X)]
    fig_dna = px.scatter(dna_df, x="PC1", y="PC2", color="Cluster", hover_name="player_name", hover_data=["runs", "batting_avg", "strike_rate"])
    apply_sportiq_theme(fig_dna, "Player DNA — PCA + K-Means Clustering (IPL 2026)", height=420)

    # 4. ML Model Metrics
    eval_path = MODEL_METADATA_DIR / "evaluation_results.json"
    eval_data = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {}
    clf_models = eval_data.get("classification_models", [])
    reg_models = eval_data.get("regression_models", [])

    def _chart_html(fig, include_js=False):
        return pio.to_html(fig, full_html=False, include_plotlyjs="cdn" if include_js else False, config={"displayModeBar": False})

    reg_rows = "".join(
        f"<tr><td>{m['model_name']}</td><td>{m['RMSE']}</td><td>{m['MAE']}</td><td>{m['R2']}</td></tr>"
        for m in reg_models
    )
    clf_rows = "".join(
        f"<tr><td>{m['model_name']}</td><td>{m['Accuracy']*100:.1f}%</td><td>{m['ROC_AUC']}</td><td>{m['F1']}</td><td>{m['Brier']}</td></tr>"
        for m in clf_models
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SportIQ — IPL 2026 Cricket Performance Intelligence</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: 'Avenir Next', 'Segoe UI', Arial, sans-serif;
      background: #EEF2FB; color: #061645;
    }}
    header {{
      background: linear-gradient(135deg, #061645 0%, #19398A 100%);
      color: #fff; padding: 48px 24px; text-align: center;
    }}
    header h1 {{ margin: 0 0 8px; font-size: clamp(2rem, 4vw, 3.25rem); letter-spacing: 0.5px; }}
    header p {{ margin: 0 auto 20px; max-width: 720px; color: #DDE5F3; font-size: 1.05rem; }}
    .badge {{
      display: inline-block; background: #F58220; color: #fff;
      font-size: 12px; font-weight: 700; padding: 5px 12px; border-radius: 999px; margin-bottom: 12px;
    }}
    .container {{ max-width: 1280px; margin: 28px auto; padding: 0 20px; }}
    .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin-bottom: 24px; }}
    .card {{
      background: #fff; border: 1px solid #DDE5F3; border-radius: 12px; padding: 20px;
      box-shadow: 0 4px 16px rgba(6,22,69,0.05); margin-bottom: 20px;
    }}
    .kpi-label {{ font-size: 12px; font-weight: 600; color: #52617C; text-transform: uppercase; }}
    .kpi-val {{ font-size: 2rem; font-weight: 800; color: #061645; margin-top: 4px; font-variant-numeric: tabular-nums; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 20px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid #DDE5F3; }}
    th {{ background: #F8FAFF; color: #19398A; }}
    .note {{
      background: #FFF7ED; border-left: 4px solid #F58220; padding: 14px 16px; border-radius: 8px;
      font-size: 14px; color: #061645; margin-bottom: 24px;
    }}
    footer {{ text-align: center; padding: 24px; color: #52617C; font-size: 13px; }}
  </style>
</head>
<body>
  <header>
    <div class="badge">IPL 2026 STATIC SHOWCASE • GITHUB PAGES</div>
    <h1>SportIQ</h1>
    <p><strong>Build teams with data, not assumptions.</strong> Interactive IPL 2026 Cricket Performance Intelligence showcase built with Python, Plotly, Scikit-learn &amp; Cricsheet data.</p>
  </header>
  <div class="container">
    <div class="note">
      <strong>Note:</strong> GitHub Pages hosts static interactive charts. For the full live Python Dash app (Playing XI Optimizer, Live Match Simulator &amp; callbacks), clone this repository and run <code>python app.py</code> or deploy with the included <code>Procfile</code> on Render / Railway.
    </div>
    <div class="kpis">
      <div class="card"><div class="kpi-label">Matches</div><div class="kpi-val">{summary.get('matches_count', 0):,}</div></div>
      <div class="card"><div class="kpi-label">Deliveries</div><div class="kpi-val">{summary.get('deliveries_count', 0):,}</div></div>
      <div class="card"><div class="kpi-label">Active Players</div><div class="kpi-val">{summary.get('players_count', 0):,}</div></div>
      <div class="card"><div class="kpi-label">Season</div><div class="kpi-val">2026</div></div>
    </div>
    <div class="grid-2">
      <div class="card">{_chart_html(fig_runs, include_js=True)}</div>
      <div class="card">{_chart_html(fig_wkts)}</div>
    </div>
    <div class="card">{_chart_html(fig_dna)}</div>
    <div class="grid-2">
      <div class="card">
        <h3>Player Runs Regression (IPL 2026 Holdout)</h3>
        <table><thead><tr><th>Model</th><th>RMSE</th><th>MAE</th><th>R²</th></tr></thead><tbody>{reg_rows}</tbody></table>
      </div>
      <div class="card">
        <h3>Chasing Win Probability (IPL 2026 Holdout)</h3>
        <table><thead><tr><th>Model</th><th>Accuracy</th><th>ROC-AUC</th><th>F1</th><th>Brier</th></tr></thead><tbody>{clf_rows}</tbody></table>
      </div>
    </div>
  </div>
  <footer>SportIQ — Foundation of Data Science Flagship Project | Data: Cricsheet IPL JSON (Season 2026)</footer>
</body>
</html>
"""
    out_file = docs_dir / "index.html"
    out_file.write_text(html, encoding="utf-8")
    print(f"[OK] Built GitHub Pages showcase at {out_file} ({out_file.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_pages()
