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
