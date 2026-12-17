# NeuCLIRBench MLIR rank discount comparison

Rank-K (QwQ) ranked first with logarithmic discounting. Rank1 took first with uniform weighting by 0.00098. The other three systems kept their positions.

| System | Log nDCG@20 | Uniform normalized gain@20 | Log rank | Uniform rank |
| --- | ---: | ---: | ---: | ---: |
| Rank-K (QwQ) | 0.506010 | 0.548307 | 1 | 2 |
| Rank1 | 0.488430 | 0.549283 | 2 | 1 |
| PLAID-X | 0.396434 | 0.439223 | 3 | 3 |
| MILCO | 0.394925 | 0.422046 | 4 | 4 |
| BM25 with document translation | 0.348558 | 0.376071 | 5 | 5 |

## Topics that moved the Rank1 versus Rank-K margin

Positive values favor Rank1. The swing is the uniform margin minus the log margin. The table includes the five largest shifts toward Rank1 and the three largest shifts toward Rank-K.

| Topic | Log margin | Uniform margin | Swing | Raw gain, Rank1 / Rank-K |
| --- | ---: | ---: | ---: | ---: |
| 353 · Nenets, reindeer, and climate change | -0.469476 | +0.000000 | +0.469476 | 8 / 8 |
| 303 · Palestinian leaders and the Abraham Accords | -0.292341 | -0.076923 | +0.215418 | 11 / 13 |
| 347 · Netflix’s entry into video games | -0.203678 | +0.000000 | +0.203678 | 5 / 5 |
| 388 · Chinese institutions in the ITER project | +0.370897 | +0.571429 | +0.200532 | 12 / 4 |
| 364 · Artists patronized by the Medici family | +0.148722 | +0.333333 | +0.184612 | 12 / 6 |
| 317 · David Bowie’s androgynous influence | +0.199533 | -0.083333 | -0.282866 | 8 / 9 |
| 233 · Snake bite from a toilet | -0.106235 | -0.285714 | -0.179480 | 15 / 21 |
| 220 · Southwest Airlines Flight 1380 | +0.109445 | -0.043478 | -0.152923 | 19 / 20 |

On topic 353 both systems retrieved all available gain, but Rank-K put its two gain-3 documents at ranks 1 and 2, compared with ranks 6 and 8 for Rank1. Topic 347 also becomes a tie once the position discount is removed. Topic 388 gives Rank1 a large uniform advantage because it retrieved 12 gain points to Rank-K’s 4.

Omitting topic 388 changes the uniform Rank1 minus Rank-K margin to -0.00451. Omitting any one of 18 of the 105 topics reverses the uniform ordering. Rank1’s topic win/tie/loss counts were 53/0/52 under log discount and 49/18/38 under uniform weighting.

## Method

The comparison uses the same five runs and 105 evaluated topics as [the baseline](baseline.tsv), with the public inputs pinned to `8f02c196151e2efcb035ce453cd866dc0d1adf39`. Both methods use the same top 20 from the baseline’s trec_eval 9.0.8 ordering, the released linear gains of 0, 1, and 3, and zero gain for unjudged documents. Each discount uses its own ideal score from the topic’s full set of human judgments. Uniform normalized gain is the sum of retrieved gains divided by the sum of the 20 largest qrel gains. The reported scores average topics equally. All 525 recomputed log scores matched the archived per-topic values.

[Per-topic scores](discount_by_topic.tsv) contains both scores, the raw gain sum, and the ideal uniform gain for each run and topic.
