# NeuCLIRBench MLIR experiments

Five public runs scored on all 105 topics in the multilingual retrieval qrels. The English query file contains 232 topics and the MLIR qrels determine the evaluation set.

| Run | nDCG@20 | Published | Judged@20 | Relevant | Irrelevant | Unjudged |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 with document translation | 0.348558 | 0.349 | 97.24% | 790 | 1,252 | 58 |
| MILCO | 0.394925 | 0.395 | 93.05% | 875 | 1,079 | 146 |
| PLAID-X | 0.396434 | 0.396 | 98.00% | 895 | 1,163 | 42 |
| Rank1 | 0.488430 | 0.488 | 98.57% | 1,193 | 877 | 30 |
| Rank-K (QwQ) | 0.506010 | 0.506 | 98.95% | 1,161 | 917 | 22 |

Counts are retrieval slots summed across topics. Each run supplied 2,100 top-20 results. All five runs match both the nDCG@20 and Judged@20 reported in Table 4 at the paper's precision. MILCO has the lowest aggregate coverage in this set. On topic 342, coverage ranges from 25% to 45% across the five runs. [NeuCLIRBench, Table 4](https://arxiv.org/html/2511.14758v1#S4.T4)

## Judgment coverage

**99 of 105 topics averaged at least 90% coverage.** On 59 topics, every result in all five lists had a human judgment. Across all topics, 10,202 of 10,500 slots were judged (97.16%).

For each topic we average Judged@20 across the five systems. Each list has 20 results, so the topic percentage equals the number of judged slots out of 100. A document retrieved by two systems counts once in each list. The [pilot pool](#pilot-pool) deduplicates documents separately.

![Mean coverage by topic and judged counts for the six topics below 90%](results/neuclir_coverage.png)

[Download PDF](results/neuclir_coverage.pdf) · [Underlying counts](results/coverage_by_topic.tsv) · [Plotting script](plot_coverage.py)

Darker cells indicate more missing judgments. Topic 342 had only 5–9 judged results per system, for 32 judged slots overall. On topic 331, MILCO had 4 judged results while each other system had 20. Across all topics, MILCO accounted for 146 of the 298 unjudged slots.

For these five runs, filling missing judgments can directly affect only 2.84% of retrieved slots. That share alone cannot tell us how much system rankings might change. The 59 fully judged topics offer a separate test of RCP scoring on already assessed documents. To isolate granularity, compare continuous and coarsened scores from the same judge on a fixed pool. Establishing which scores better predict report quality still requires downstream evaluation.

## Rank discount comparison

We rescored the same top 20 under logarithmic discounting and uniform weighting. Rank-K (QwQ) leads under log discounting. Rank1 leads under uniform weighting by 0.00098, and omitting one topic can reverse that lead. See the [comparison and topic analysis](results/discount_comparison.md).

## Inputs

The benchmark source is `neuclir/bench` at revision `8f02c196151e2efcb035ce453cd866dc0d1adf39`. The local `inputs/` directory preserves the repository paths. [Pinned dataset documentation](https://huggingface.co/datasets/neuclir/bench/blob/8f02c196151e2efcb035ce453cd866dc0d1adf39/README.md)

| Source path | Use or selection rationale |
| --- | --- |
| `README.md` | Pinned dataset documentation and split definitions |
| `data/news.eng.tsv` | Canonical English queries |
| `data/qrels.mlir.gains.txt` | Pooled MLIR human judgments with benchmark gains |
| `runs/bm25dt_mlir_na.trec` | Lexical retrieval on translated documents |
| `runs/milco_mlir_na.trec` | Learned sparse retrieval |
| `runs/plaidx_mlir_na.trec` | Multi-vector dense retrieval with late interaction |
| `runs/rank1_mlir_na.trec` | Pointwise reranking of Fusion |
| `runs/qwq_mlir_na.trec` | Listwise reranking of Fusion |

## Scoring and validation

- nDCG uses the released gains directly, with log-base-2 rank discount and an ideal ranking from all qrels for that topic. The mean weights all 105 MLIR topics equally.
- A matching topic–document qrel with gain 1 or 3 counts as judged relevant. Gain 0 counts as judged irrelevant under the benchmark mapping, which includes assessments originally marked marginal. A missing qrel counts as unjudged and contributes zero gain to nDCG. Judged@20 divides the number of assessed results by 20. Missing result slots, if any, have a separate count.
- All tables and the pilot use the same rank order. The script emulates `trec_eval` 9.0.8 by reading scores at single precision, sorting descending by score, and breaking ties by descending document ID. This reproduces the published baseline. In particular, sorting Rank1 by double-precision score gives 0.491870, whereas the 9.0.8 convention gives 0.488430 and matches the paper. BM25's submitted ranks start at zero. Pilot records include the one-based evaluation rank and the original submitted rank. [NIST trec_eval 9.0.8](https://github.com/usnistgov/trec_eval/releases/tag/v9.0.8)
- Every qrel topic and every run topic resolves to the English query file. Every selected run covers all 105 qrel topics with at least 20 results. The manifest lists run topics outside the MLIR qrels. The script checks the UUID format and rejects duplicate topic–document keys. Exact ID joins to the MLIR qrels match 93.05–98.95% of top-20 results per run. Corpus lookup for individual unjudged IDs is still pending.
- The archived result includes an independent check with the NIST `trec_eval` 9.0.8 executable. All 525 per-topic nDCG scores and five means agree within its four-decimal output precision.

## Pilot pool

The script sorts the distinct coverage counts across complete topics, samples five equally spaced indices from the lowest to highest, and takes the lowest numeric topic ID at each selected count. Coverage here counts judged slots across the five top-20 lists before deduplication. The selection intentionally spans the observed coverage range.

| Topic | Judged slots out of 100 | Unique documents | Relevant | Irrelevant | Unjudged |
| --- | ---: | ---: | ---: | ---: | ---: |
| 342 | 32 | 50 | 12 | 4 | 34 |
| 234 | 81 | 76 | 18 | 39 | 19 |
| 200 | 92 | 73 | 34 | 31 | 8 |
| 227 | 96 | 70 | 23 | 43 | 4 |
| 206 | 100 | 54 | 30 | 24 | 0 |
| **Total** | **401** | **323** | **117** | **141** | **65** |

The JSONL export has one record per topic–document pair, with the query text, document ID, qrel gain, judgment status, and every source run and rank. A JSON `null` gain identifies an unjudged pair. For RCP, the remaining inputs are document text keyed by these IDs, a choice of native text or English translations and a truncation policy, and a judge model plus the Stage A and Stage B settings. Keep the existing human gains available for evaluation and separate from the judge prompts. [NeuCLIR document collection](https://huggingface.co/datasets/neuclir/neuclir1)

## Reproduce

From the workspace root, run with Python 3.11 or later. The included inputs allow the evaluation to run offline with the standard library.

```sh
python3 neuclir_mlir/evaluate.py
```

Use `--download` to retrieve any missing inputs from the pinned revision. Pass `--trec-eval /path/to/trec_eval` with version 9.0.8 to repeat the independent check. The verification fields record whether that executable was used. Pass `--output-dir /path/to/results` to preserve the existing result files.

To regenerate the discount scores from the same inputs, run:

```sh
python3 neuclir_mlir/compare_discounts.py > /tmp/neuclir_discount_by_topic.tsv
```

To regenerate the coverage figure from the saved TSV, install the optional plotting dependencies and run the script from the repository root.

```sh
python3 -m pip install numpy matplotlib
python3 neuclir_mlir/plot_coverage.py
```

| Output | Contents |
| --- | --- |
| [Coverage figure](results/neuclir_coverage.png) · [PDF](results/neuclir_coverage.pdf) | Topic coverage and per-system counts for topics below 90% |
| [baseline.tsv](results/baseline.tsv) | Run-level scores, published references, and coverage totals |
| [coverage_by_topic.tsv](results/coverage_by_topic.tsv) | 525 per-run/topic records with coverage counts, nDCG, and rank-order flags |
| [discount_comparison.md](results/discount_comparison.md) | System rankings and the topics that shifted the top-two margin |
| [discount_by_topic.tsv](results/discount_by_topic.tsv) | Both scores and gain totals for all 525 run–topic pairs |
| [short_topics.tsv](results/short_topics.tsv) | Evaluated topics with fewer than 20 results, empty in this run |
| [pilot_topics.tsv](results/pilot_topics.tsv) | Selected query texts and deduplicated counts |
| [pilot_pool.jsonl](results/pilot_pool.jsonl) | 323 query–document pairs and their provenance |
| [manifest.json](results/manifest.json) | Exact source URLs, input SHA-256 hashes, run selection rationale, and compatibility checks |
