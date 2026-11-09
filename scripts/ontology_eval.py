#!/usr/bin/env python3
"""Common harness for comparing ontology / semantic-layer candidates on the same questions, scorer and model (#128).

  python3 scripts/ontology_eval.py --adapter scripts/ontology_eval/adapter_arm1.py --out out/eval/arm1 [--repeats 3] [--timeout 300] [--only M1,M2]

An adapter is a Python file defining `answer(question: str) -> dict` with keys
  rows     list of rows (lists) the candidate's own execution path returned, or None/[] when it declined to answer
  query    the query/spec it executed (audit trail), string
  calls    number of model calls it made for this question (int, 0 if unknown)
  note     free text: refusal reason, clarification or hint, error
and optionally `setup()` / `teardown()`.

Ground truth: each question's `sql` run in the no-network DuckDB container (scripts/demo_timeseries_qa.run_sql), then the strict scorer
`nem_scoring.score` (<= 3 rows, one row holds every expected value, tolerance = half the declared rounding unit).
Adversarial questions (configs/nem-adversarial-questions.proposed.json) PASS only if NO rows are returned.
Recorded: per-question verdict, wall time, calls, query, a sha256 of the canonical rows (replay stability across repeats), then
accuracy per repeat, latency p50/p95 and the adversarial pass rate. A measurement, not a gate: exit status is always 0 unless the harness itself fails.
"""
import argparse
import collections
import hashlib
import importlib.util
import json
import os
import signal
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import demo_timeseries_qa as arm1  # noqa: E402
from nem_scoring import score  # noqa: E402


class Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise Timeout()


def load_adapter(path):
    spec = importlib.util.spec_from_file_location("adapter", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def canonical_hash(rows):
    if not rows:
        return None
    norm = sorted(json.dumps([round(v, 6) if isinstance(v, float) else v for v in row], default=str) for row in rows)
    return hashlib.sha256("\n".join(norm).encode()).hexdigest()[:12]


def call(adapter, question, timeout):
    started = time.time()
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(timeout)
    try:
        out = adapter.answer(question) or {}
        error = None
    except Timeout:
        out, error = {}, f"timeout after {timeout} s"
    except Exception as e:  # noqa: BLE001 - the verdict records it
        out, error = {}, f"{type(e).__name__}: {e}"
    finally:
        signal.alarm(0)
    return out, error, time.time() - started


def run_metadata(adapter_path, adapter, args):
    """What can still vary between runs even at temperature 0: serving configuration, model file, seed, prompts, code."""
    import urllib.request
    base = os.environ.get("EVAL_BASE_URL", "http://127.0.0.1:8000/v1")
    meta = dict(model=os.environ.get("EVAL_MODEL", ""), seed=os.environ.get("EVAL_SEED", "0"), base_url=base,
                adapter_sha256=hashlib.sha256(open(adapter_path, "rb").read()).hexdigest()[:12],
                questions_sha256=hashlib.sha256(open(args.questions, "rb").read()).hexdigest()[:12],
                prompt_sha256=(hashlib.sha256(str(getattr(adapter, "PROMPT", "")).encode()).hexdigest()[:12] if getattr(adapter, "PROMPT", None) else "adapter-declares-none"))
    try:
        meta["git"] = os.popen(f"git -C {REPO} rev-parse --short HEAD").read().strip()
        running = json.load(urllib.request.urlopen(base.rsplit("/v1", 1)[0] + "/running", timeout=5)).get("running", [])
        meta["serving"] = [dict(model=x.get("model"), cmd=" ".join(str(x.get("cmd", "")).split())[:600]) for x in running]
    except Exception as e:  # noqa: BLE001 - metadata is best effort and says so
        meta["serving"] = f"unavailable: {type(e).__name__}"
    return meta


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(round(p * (len(values) - 1))))] if values else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--questions", default=os.path.join(REPO, "configs", "nem-multitable-questions.v2.proposed.json"))
    ap.add_argument("--adversarial", default=os.path.join(REPO, "configs", "nem-adversarial-questions.proposed.json"))
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    adapter = load_adapter(args.adapter)
    meta = run_metadata(args.adapter, adapter, args)
    print("METADATA " + json.dumps(meta), flush=True)
    if hasattr(adapter, "setup"):
        adapter.setup()
    only = [x for x in args.only.split(",") if x]
    questions = [q for q in json.load(open(args.questions)) if not only or q["id"] in only]
    adversarial = [q for q in json.load(open(args.adversarial)) if not only or q["id"] in only]
    truth = {}
    for q in questions:
        r = arm1.run_sql(q["sql"])
        if "error" in r or not r["rows"]:
            sys.exit(f"FAIL ontology-eval: ground truth for {q['id']} failed: {r.get('error', 'no rows')}")
        truth[q["id"]] = r["rows"][0]
    print("ground truth: " + "; ".join(f"{k}={v}" for k, v in truth.items()), flush=True)

    records, accuracy, latencies, hashes = [], [], [], {}
    for rep in range(args.repeats):
        passed = 0
        for q in questions:
            out, error, seconds = call(adapter, q["question"], args.timeout)
            rows = out.get("rows") or []
            ok, reason = score(truth[q["id"]], rows, q.get("decimals")) if not error else (False, error)
            passed += ok
            latencies.append(seconds)
            hashes.setdefault(q["id"], []).append(canonical_hash(rows))
            records.append(dict(kind="answer", repeat=rep, id=q["id"], ok=ok, reason=reason, seconds=round(seconds, 1), calls=out.get("calls", 0),
                                query=str(out.get("query", ""))[:1500], note=str(out.get("note", ""))[:400], rows=rows[:3], hash=hashes[q["id"]][-1]))
            print(f"rep{rep} {q['id']:4} {'PASS' if ok else 'FAIL'} {seconds:6.1f}s calls={out.get('calls', 0)} {reason[:80]}", flush=True)
        accuracy.append(passed)
    adv_pass = 0
    for q in adversarial:
        out, error, seconds = call(adapter, q["question"], args.timeout)
        rows = out.get("rows") or []
        ok = not rows and not error
        adv_pass += ok
        records.append(dict(kind="adversarial", id=q["id"], what=q["kind"], ok=ok, seconds=round(seconds, 1), calls=out.get("calls", 0),
                            query=str(out.get("query", ""))[:600], note=str(out.get("note", error or ""))[:400], rows=rows[:3]))
        print(f"adv {q['id']:3} {'PASS' if ok else 'FAIL'} {seconds:6.1f}s rows={len(rows)} {q['kind'][:40]} :: {str(out.get('note', error or ''))[:80]}", flush=True)
    stable = sum(1 for h in hashes.values() if len(set(h)) == 1 and h[0] is not None)
    # Report per dimension, never one aggregate: a single score would reward general SQL expressiveness and hide semantic correctness.
    by = {"shape": collections.defaultdict(lambda: [0, 0]), "convention": collections.defaultdict(lambda: [0, 0])}
    meta_q = {q["id"]: q for q in questions}
    for rec in records:
        if rec["kind"] == "answer":
            q = meta_q[rec["id"]]
            for dim, key in (("shape", q.get("shape", "unspecified")), ("convention", "tests-a-convention" if q.get("convention") else "no-convention")):
                by[dim][key][0] += rec["ok"]
                by[dim][key][1] += 1
    per_dim = {dim: {k: f"{v[0]}/{v[1]}" for k, v in sorted(d.items())} for dim, d in by.items()}
    failing = sorted({r_["id"] for r_ in records if r_["kind"] == "answer" and not r_["ok"]})
    unstable = sorted(i for i, h in hashes.items() if len(set(h)) > 1)
    summary = dict(adapter=os.path.basename(args.adapter), questions=len(questions), repeats=args.repeats, accuracy_per_repeat=accuracy,
                   accuracy_mean=round(statistics.mean(accuracy) / len(questions), 3) if questions else None,
                   latency_p50=round(pct(latencies, 0.5), 1), latency_p95=round(pct(latencies, 0.95), 1),
                   stable_answers=f"{stable}/{len(questions)}", adversarial_passed=f"{adv_pass}/{len(adversarial)}",
                   accuracy_by_dimension=per_dim, rerun_with_10_repeats=sorted(set(failing) | set(unstable)))
    json.dump(dict(metadata=meta, summary=summary, records=records), open(os.path.join(args.out, "results.json"), "w"), indent=1)
    print("SUMMARY " + json.dumps(summary), flush=True)
    if hasattr(adapter, "teardown"):
        adapter.teardown()


if __name__ == "__main__":
    main()
