#!/usr/bin/env python3
"""Print per-topic logarithmic and uniform top-20 scores as TSV."""

import csv
import sys

from evaluate import CUTOFF, QRELS, QUERIES, ROOT, RUNS, evaluate_run, read_qrels, read_queries


def main():
    qrels = read_qrels(ROOT / "inputs" / QRELS)
    queries = read_queries(ROOT / "inputs" / QUERIES)
    known_docs = {doc_id for judgments in qrels.values() for doc_id in judgments}
    ideal_gains = {
        topic: sum(sorted(judgments.values(), reverse=True)[:CUTOFF])
        for topic, judgments in qrels.items()
    }

    scores = {}
    for run in RUNS:
        summary, rows, hits, _ = evaluate_run(run, queries, qrels, known_docs, None)
        topic_scores = {}
        for row in rows:
            topic = row["topic_id"]
            gain = sum(qrels[topic].get(doc_id, 0) for doc_id, _ in hits[topic])
            ideal_gain = ideal_gains[topic]
            uniform = gain / ideal_gain if ideal_gain else 0.0
            topic_scores[topic] = (row["ndcg_at_20"], uniform, gain, ideal_gain)
        scores[run] = (summary["ndcg_at_20"], topic_scores)

    runs_by_log_score = sorted(scores, key=lambda run: scores[run][0], reverse=True)
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow((
        "topic_id", "query", "run", "log_ndcg_at_20", "uniform_normalized_gain_at_20",
        "retrieved_gain_at_20", "ideal_gain_at_20",
    ))
    for topic in sorted(qrels, key=int):
        for run in runs_by_log_score:
            writer.writerow((topic, queries[topic], run, *scores[run][1][topic]))


if __name__ == "__main__":
    main()
