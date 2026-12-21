# LLM retrieval research

This project studies how rubric-calibrated preferences (RCP) and information coverage can improve retrieval evaluation for retrieval-augmented generation (RAG). The first experiment establishes a human-judgment baseline for NeuCLIRBench multilingual retrieval.

| Start here | What you’ll find |
| --- | --- |
| [NeuCLIRBench experiment](neuclir_mlir/README.md) | Experimental setup, input sources, and commands to reproduce the results |
| [Human-judgment baseline](neuclir_mlir/results/baseline.tsv) | nDCG@20 and judgment coverage for five public runs across 105 topics |
| [Judgment coverage](neuclir_mlir/README.md#judgment-coverage) | Coverage plots for all 105 topics and a breakdown of the six below 90% |
| [Rank discount comparison](neuclir_mlir/results/discount_comparison.md) | Rankings under logarithmic and uniform weighting, with the topics that drove the change |
| [RCP pilot pool](neuclir_mlir/results/pilot_pool.jsonl) | 323 query–document pairs across five topics, including 65 unjudged pairs |
| [Foundational papers](foundational_papers/) | The RCP and *Beyond Relevance* papers |

Human judgments cover 93–99% of the top 20 by run. Uniform weighting swaps the top two systems, with a lead of about 0.001. The next experiment is to compare document-level RCP and Count judgments on the pilot.
