"""Usage: python neuclir_mlir/plot_coverage.py"""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

out = Path(__file__).parent / "results"
runs = ['bm25dt', 'milco', 'plaidx', 'rank1', 'qwq']
names = ['BM25-DT', 'MILCO', 'PLAID-X', 'Rank1', 'Rank-K (QwQ)']

judged = {}
with open(out / 'coverage_by_topic.tsv') as f:
    for row in csv.DictReader(f, delimiter='\t'):
        assert int(row['retrieved_at_20']) == 20
        judged.setdefault(row['topic_id'], {})[row['run']] = 20 - int(row['unjudged'])

topics = sorted(judged, key=lambda t: sum(judged[t].values()))
counts = np.array([[judged[t][r] for r in runs] for t in topics])
coverage = counts.mean(axis=1) / 20 * 100

fig, (ax, heat) = plt.subplots(2, 1, figsize=(8, 7), layout='tight')
ax.plot(range(1, len(topics) + 1), coverage, '.', color='teal')
ax.axhline(90, color='gray', ls='--', lw=0.8)
for i, topic in enumerate(topics[:3]):
    ax.annotate(f'{topic} ({coverage[i]:.0f}%)', (i + 1, coverage[i]),
                xytext=(7, 0), textcoords='offset points', va='center')
ax.set(title='NeuCLIR MLIR judgment coverage across five systems',
       xlabel='Topics ordered by coverage', ylabel='Mean judged@20 (%)',
       xticks=[1, 20, 40, 60, 80, len(topics)], ylim=(25, 105))

low = counts[coverage < 90]
heat.imshow(20 - low, cmap='Oranges', aspect='auto', vmin=0, vmax=20)
heat.set_title('Topics below 90% mean coverage — judged results out of 20')
heat.set_yticks(range(len(low)), [f'{t} ({p:.0f}%)' for t, p in zip(topics, coverage) if p < 90])
heat.set_xticks(range(len(runs)), [f'{s}\n{m:.1%}' for s, m in zip(names, counts.mean(axis=0) / 20)])
heat.set_xlabel('System and mean coverage across all topics')
for (i, j), n in np.ndenumerate(low):
    heat.text(j, i, str(n), ha='center', va='center', color='white' if n < 7 else 'black')

fig.savefig(out / 'neuclir_coverage.pdf')
fig.savefig(out / 'neuclir_coverage.png', dpi=200)
