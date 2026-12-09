"""Generate presentation figures only from committed evaluation summaries."""
import json
from pathlib import Path
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results' / 'figures'; OUT.mkdir(parents=True, exist_ok=True)
data = json.loads((ROOT / 'results/temporal/lstm_daily/evaluation.json').read_text())['results']
h = [1, 2, 3, 7]
labels = [f'{x} day' for x in h]
for metric, ylabel, title in [('rmse_m','RMSE (m)','RMSE by forecast horizon'), ('mae_m','MAE (m)','MAE by forecast horizon'), ('nse','NSE','NSE by forecast horizon')]:
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=180)
    lstm = [data[str(x)]['model'][metric] for x in h]
    base = [data[str(x)]['persistence'][metric] for x in h]
    x = range(len(h)); w=.36
    ax.bar([i-w/2 for i in x], lstm, w, label='LSTM')
    ax.bar([i+w/2 for i in x], base, w, label='Persistence')
    ax.set_xticks(list(x), labels); ax.set_ylabel(ylabel); ax.set_title(title)
    ax.grid(axis='y', alpha=.25); ax.legend(); fig.tight_layout()
    fig.savefig(OUT / f'temporal_{metric}_comparison.png'); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4.2), dpi=180)
metrics = ['IoU','Dice','Precision','Recall']; vals = [.773785,.872468,.804951,.952348]
ax.bar(metrics, vals, color=['#2563eb','#0ea5e9','#14b8a6','#22c55e']); ax.set_ylim(0,1); ax.set_ylabel('Score'); ax.set_title('Group E U-Net test metrics')
ax.grid(axis='y', alpha=.25); fig.tight_layout(); fig.savefig(OUT/'group_e_metrics.png'); plt.close(fig)
print('wrote', len(list(OUT.glob('*.png'))), 'figures to', OUT)
