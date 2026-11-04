#!/usr/bin/env python3
"""Reproduce the NeuCLIRBench MLIR human-qrel baseline and RCP pilot pool."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import mean
from struct import Struct
import subprocess
from urllib.request import urlretrieve


ROOT = Path(__file__).resolve().parent
REVISION = "8f02c196151e2efcb035ce453cd866dc0d1adf39"
REPOSITORY = "https://huggingface.co/datasets/neuclir/bench"
PAPER = "https://arxiv.org/html/2511.14758v1#S4.T4"
QUERIES = "data/news.eng.tsv"
QRELS = "data/qrels.mlir.gains.txt"
CUTOFF = 20
FLOAT32 = Struct("=f")
UUID = re.compile(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}")
RUNS = {
    "bm25dt": ("BM25 with document translation", "Lexical matching on translated documents", 0.349, 0.97),
    "milco": ("MILCO", "Learned sparse multilingual retrieval", 0.395, 0.93),
    "plaidx": ("PLAID-X", "Dense multi-vector retrieval with late interaction", 0.396, 0.98),
    "rank1": ("Rank1", "Pointwise reranking of the Fusion baseline", 0.488, 0.99),
    "qwq": ("Rank-K (QwQ)", "Listwise reranking of the Fusion baseline", 0.506, 0.99),
}
COUNTS = ("retrieved_at_20", "judged_relevant", "judged_irrelevant", "unjudged", "missing_slots")


def run_path(run):
    return f"runs/{run}_mlir_na.trec"


def load_inputs(download):
    sources = {}
    for relative in ("README.md", QUERIES, QRELS, *(run_path(run) for run in RUNS)):
        path = ROOT / "inputs" / relative
        url = f"{REPOSITORY}/resolve/{REVISION}/{relative}"
        if download and not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            partial = path.with_suffix(path.suffix + ".part")
            urlretrieve(url, partial)
            partial.replace(path)
        if not path.is_file():
            raise ValueError(f"Missing {path}. Use --download to fetch the pinned inputs.")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        sources[relative] = {"url": url, "bytes": path.stat().st_size, "sha256": digest}
    return sources


def read_queries(path):
    queries = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        topic, query = line.split("\t", 1)
        if not topic.isdecimal() or topic in queries or not query.strip():
            raise ValueError(f"Invalid or duplicate query {topic} in {path}")
        queries[topic] = query
    return queries


def read_qrels(path):
    qrels = defaultdict(dict)
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            topic, _, doc, raw_grade = line.split()
            grade = int(raw_grade)
            if grade not in (0, 1, 3) or not UUID.fullmatch(doc) or doc in qrels[topic]:
                raise ValueError(f"Invalid or duplicate MLIR qrel: {line.rstrip()}")
            qrels[topic][doc] = grade
    return qrels


def read_run(path):
    rankings = defaultdict(dict)
    tags = set()
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            topic, _, doc, raw_rank, raw_score, tag = line.split()
            score, rank = float(raw_score), int(raw_rank)
            if not UUID.fullmatch(doc) or not math.isfinite(score) or doc in rankings[topic]:
                raise ValueError(f"Invalid or duplicate run entry: {line.rstrip()}")
            # The paper's results reproduce with the float32 score parser in trec_eval 9.0.8.
            score = FLOAT32.unpack(FLOAT32.pack(score))[0]
            rankings[topic][doc] = (score, rank)
            tags.add(tag)
    return rankings, sorted(tags)


def dcg(grades):
    return sum(grade / math.log2(rank + 1) for rank, grade in enumerate(grades, 1))


def judgment_status(grade):
    if grade is None:
        return "unjudged"
    return "judged_relevant" if grade > 0 else "judged_irrelevant"


def verify_trec_eval(executable, path, per_topic):
    output = subprocess.check_output(
        [executable, "-q", "-c", "-m", "ndcg_cut.20", str(ROOT / "inputs" / QRELS), str(path)],
        text=True,
    )
    reference = {line.split()[1]: float(line.split()[2]) for line in output.splitlines()}
    expected = {row["topic_id"]: row["ndcg_at_20"] for row in per_topic}
    expected["all"] = mean(expected.values())
    if reference.keys() != expected.keys() or any(
        abs(reference[topic] - expected[topic]) > 0.000050001 for topic in expected
    ):
        raise ValueError(f"trec_eval verification failed for {path}")
    return reference["all"]


def evaluate_run(run, queries, qrels, known_docs, trec_eval):
    path = ROOT / "inputs" / run_path(run)
    rankings, tags = read_run(path)
    extra_topics = rankings.keys() - qrels.keys()
    unknown_topics = rankings.keys() - queries.keys()
    if unknown_topics:
        raise ValueError(f"{run} contains unknown query IDs: {sorted(unknown_topics)}")
    per_topic, top_by_topic = [], {}
    for topic, judgments in qrels.items():
        ranking = rankings.get(topic, {})
        # Sort by score and then by descending document ID, as in trec_eval.
        top = sorted(ranking, key=lambda doc: (ranking[doc][0], doc), reverse=True)[:CUTOFF]
        top_by_topic[topic] = [(doc, ranking[doc][1]) for doc in top]
        submitted_top = sorted(ranking, key=lambda doc: ranking[doc][1])[:CUTOFF]
        counts = Counter(judgment_status(judgments.get(doc)) for doc in top)
        ideal = dcg(sorted(judgments.values(), reverse=True)[:CUTOFF])
        per_topic.append({
            "run": run, "topic_id": topic, "retrieved_total": len(ranking),
            "retrieved_at_20": len(top), "judged_relevant": counts["judged_relevant"],
            "judged_irrelevant": counts["judged_irrelevant"], "unjudged": counts["unjudged"],
            "missing_slots": CUTOFF - len(top),
            "judged_at_20": (len(top) - counts["unjudged"]) / CUTOFF,
            "ndcg_at_20": dcg(judgments.get(doc, 0) for doc in top) / ideal if ideal else 0.0,
            "top_20_order_differs_from_submitted": top != submitted_top,
            "top_20_membership_differs_from_submitted": set(top) != set(submitted_top),
        })
    model, selection_reason, published_ndcg, published_judged = RUNS[run]
    n = len(per_topic)
    ndcg = mean(row["ndcg_at_20"] for row in per_topic)
    judged = mean(row["judged_at_20"] for row in per_topic)
    summary = {
        "run": run, "model": model, "topics": n, "ndcg_at_20": ndcg,
        "published_ndcg_at_20": published_ndcg, "matches_published_ndcg": round(ndcg, 3) == published_ndcg,
        "trec_eval_ndcg_at_20": verify_trec_eval(trec_eval, path, per_topic) if trec_eval else None,
        "judged_at_20": judged, "published_judged_at_20": published_judged,
        "matches_published_judged": round(judged, 2) == published_judged,
        **{key: sum(row[key] for row in per_topic) for key in COUNTS},
        "topics_short_of_20": sum(row["missing_slots"] > 0 for row in per_topic),
    }
    details = {
        "file": run_path(run), "model": model, "selection_reason": selection_reason,
        "run_tags": tags, "topics_in_run": len(rankings), "topics_without_mlir_qrels": sorted(extra_topics, key=int),
        "evaluation_topics_missing_from_run": sorted(qrels.keys() - rankings.keys(), key=int),
        "evaluation_topics_with_no_top_20_qrel_matches": [
            row["topic_id"] for row in per_topic if row["judged_at_20"] == 0
        ],
        "top_20_slots_matching_any_mlir_qrel_doc_id": sum(
            doc in known_docs for hits in top_by_topic.values() for doc, _ in hits
        ),
        "topics_with_top_20_order_difference": sum(row["top_20_order_differs_from_submitted"] for row in per_topic),
        "topics_with_top_20_membership_difference": sum(
            row["top_20_membership_differs_from_submitted"] for row in per_topic
        ),
        "submitted_rank_origins": sorted({min(rank for _, rank in docs.values()) for docs in rankings.values()}),
    }
    return summary, per_topic, top_by_topic, details


def make_pilot(queries, qrels, top_by_run, per_topic):
    by_topic = defaultdict(list)
    for row in per_topic:
        by_topic[row["topic_id"]].append(row)
    representative = {}
    for topic in sorted(qrels, key=int):
        rows = by_topic[topic]
        if any(row["missing_slots"] for row in rows):
            continue
        judged_slots = sum(row["judged_relevant"] + row["judged_irrelevant"] for row in rows)
        representative.setdefault(judged_slots, topic)
    levels = sorted(representative)
    if len(levels) < 5:
        raise ValueError("Fewer than five distinct coverage levels among complete topics")
    selected = [levels[(len(levels) - 1) * index // 4] for index in range(5)]
    topics, pool = [], []
    for level in selected:
        topic = representative[level]
        sources = defaultdict(list)
        for run, hits in top_by_run.items():
            for rank, (doc, submitted_rank) in enumerate(hits[topic], 1):
                sources[doc].append({"run": run, "rank": rank, "submitted_rank": submitted_rank})
        counts = Counter()
        for doc, entries in sorted(sources.items()):
            grade = qrels[topic].get(doc)
            status = judgment_status(grade)
            counts[status] += 1
            pool.append({
                "topic_id": topic, "query": queries[topic], "doc_id": doc, "qrel_gain": grade,
                "judgment_status": status, "sources": entries,
            })
        topics.append({
            "topic_id": topic, "query": queries[topic], "judged_slots": level,
            "retrieved_slots": CUTOFF * len(top_by_run), "unique_documents": len(sources),
            **{status: counts[status] for status in ("judged_relevant", "judged_irrelevant", "unjudged")},
        })
    return topics, pool


def write_table(path, rows, fieldnames=None):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames or list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Fetch missing pinned public inputs.")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results")
    parser.add_argument("--trec-eval", help="Optional path to trec_eval 9.0.8 for verification.")
    args = parser.parse_args()

    inputs = load_inputs(args.download)
    queries = read_queries(ROOT / "inputs" / QUERIES)
    qrels = read_qrels(ROOT / "inputs" / QRELS)
    qrels = {topic: qrels[topic] for topic in sorted(qrels, key=int)}
    if qrels.keys() - queries.keys():
        raise ValueError("Some MLIR qrel topics lack English query text.")
    known_docs = {doc for judgments in qrels.values() for doc in judgments}
    summaries, all_rows, top_by_run, runs = [], [], {}, {}
    for run in RUNS:
        summary, rows, top_by_run[run], runs[run] = evaluate_run(
            run, queries, qrels, known_docs, args.trec_eval
        )
        summaries.append(summary)
        all_rows.extend(rows)
    pilot_topics, pool = make_pilot(queries, qrels, top_by_run, all_rows)
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    write_table(out / "baseline.tsv", summaries)
    write_table(out / "coverage_by_topic.tsv", all_rows)
    write_table(out / "short_topics.tsv", [row for row in all_rows if row["missing_slots"]], list(all_rows[0]))
    write_table(out / "pilot_topics.tsv", pilot_topics)
    with (out / "pilot_pool.jsonl").open("w", encoding="utf-8") as stream:
        for row in pool:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    manifest = {
        "dataset": "neuclir/bench", "revision": REVISION, "task": "mlir", "cutoff": CUTOFF,
        "published_reference": PAPER, "inputs": inputs, "runs": runs,
        "english_query_count": len(queries), "evaluation_topic_count": len(qrels),
        "qrel_gain_counts": dict(sorted(Counter(g for q in qrels.values() for g in q.values()).items())),
        "score_convention": "trec_eval 9.0.8 ndcg_cut.20 (linear qrel gains, float32 score ordering)",
        "trec_eval_cross_checked": bool(args.trec_eval),
        "pilot_rule": "Among complete topics, take the lowest numeric topic ID at each distinct coverage level. "
                      "Select the min, lower quartile, median, upper quartile, and max of those levels by index.",
        "pilot_topic_ids": [row["topic_id"] for row in pilot_topics],
        "pilot_query_document_pairs": len(pool),
        "pilot_judgment_counts": dict(Counter(row["judgment_status"] for row in pool)),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Evaluated {len(RUNS)} runs on {len(qrels)} MLIR topics. "
          f"Pilot: {len(pilot_topics)} topics, {len(pool)} query–document pairs.")


if __name__ == "__main__":
    main()
