# Ontology candidate evaluation protocol (#128)

Ontology is a requirement; Auto Ontology, MetricFlow and Boring Semantic Layer are candidates; plain text-to-SQL with the verified schema (arm 1) is the baseline.

All candidates run the SAME harness (`scripts/ontology_eval.py`) with the SAME:
- model: `qwen3.8-flash-next` through llama-swap (`EVAL_BASE_URL`, `EVAL_MODEL`), temperature 0;
- questions: `configs/nem-multitable-questions.v2.proposed.json` (admitted by `just nem-question-lint`) and `configs/nem-adversarial-questions.proposed.json`;
- scorer: `scripts/nem_scoring.py` (strict; adversarial PASS only if no rows are returned);
- data: the five NEMOSIS parquet tables, 2025-09-01;
- repeats: 3 per question; 300 s per question; GPU serialised with `flock /tmp/rv/eval/gpu.lock`.

Each candidate adds ONLY an adapter (`scripts/ontology_eval/adapter_<name>.py`), its setup (containers, volumes, no host installs) and its semantic model files; the model must be authored from the schema alone, never from the question answers.

Report per candidate (requirements are `docs`-level R1-R11 from the session; observations must be commands with outputs):
accuracy (mean and per repeat), latency p50/p95, adversarial pass rate, answer stability (same rows hash across repeats), audit completeness (is the executed query/spec recorded per answer), authoring effort (lines/time to model the 5 tables), install effort (commands, image size, arch), licence file, and each question the approach CANNOT express (a finding, not a failure to hide).

## Review amendments (independent review, adopted)

- **Different problems, different scores.** Auto Ontology discovers or builds semantic structure; MetricFlow compiles governed metric definitions; Boring Semantic Layer exposes a semantic query API; plain text-to-SQL infers both semantics and query structure. One aggregate accuracy would reward general SQL expressiveness and hide semantic correctness, governance and operational cost. The harness therefore reports accuracy BY DIMENSION (query shape: simple aggregate, post-aggregate filter, cross-fact join, multi-step, ranking; and whether the question tests a stated convention), the adversarial pass rate as the governance signal, and operational cost (install, authoring, latency) separately. Selection is made from the capability profile; an overall mean is printed only for orientation.
- **Fixed temperature is not determinism.** Each run records the seed (`EVAL_SEED`, sent where the adapter supports it), the model name, the llama-swap `/running` command line (model file and serving parameters), a prompt hash (adapters expose `PROMPT`), the adapter, question-file and git hashes. Adapters whose model calls cannot take a seed say so in their report.
- **Three repeats is a screen.** Use 3 to screen; re-run the questions the summary lists in `rerun_with_10_repeats` (failures and unstable answers) and every finalist with 10 repeats (`--repeats 10 --only <ids>`).
