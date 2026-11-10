RECONSTRUCTED LOG - no live authoring log was kept for this candidate. Every timestamp below is a filesystem mtime
(UTC, taken with `stat`/`date -u -r` at freeze time 2026-11-10T03:29:40Z); the local timezone is UTC+11, so 02:20Z is
13:20 local. An mtime is the moment a file was last written, not the start or end of the thinking that produced it.
Read the caveats at the bottom before using authoring_minutes.

earliest mtime of any frozen file (scripts/ontology_eval/decomp_setup.py) 2026-11-10T02:20:00Z
views.sql written 2026-11-10T02:20:51Z (same minute as decomp_setup.py - the two are written together: setup runs this file)
adapter_decomp.py last edit 2026-11-10T03:12:27Z (out/nem/nem.duckdb is touched 03:13:00Z, consistent with
  decomp_setup.py being run against the container right after that edit; the mtime does not prove a scored dev run)
gold-specs.json last written 2026-11-10T03:22:30Z - i.e. in the freeze session itself, ~7 min before the tag, not earlier
freeze (frozen_at in FREEZE.json) 2026-11-10T03:29:40Z

authoring_minutes = 70 = span first frozen-file mtime (02:20:00Z) -> frozen_at (03:29:40Z).

CAVEATS (why this is weaker evidence than the malloy arm's log):
- Session structure: authoring proceeded across several pi sessions interrupted by context-overflow restarts. The count
  and duration of those restarts are operator-reported, not measured here - there are no pi session logs for this
  worktree under ~/.pi/agent/sessions, so a restart could be hiding in any of the ~52 min gap between the views.sql
  mtime (02:20:51Z) and the adapter_decomp.py mtime (03:12:27Z).
- The 70 min is a file-touch window, not measured model time. It mixes writing, container/data work and queue or restart
  waits, and cannot be decomposed.
- It also under-counts: predecessor scratch work in this worktree predates the first frozen mtime (out/nem/nem.duckdb
  and out/nemosis/*.parquet 2026-11-10T01:34Z, scratch out/nem/vtest.duckdb 01:45Z, benchmarks/ontology/ dir created
  01:54Z), roughly 26-46 min of data prep and exploration that never touched a frozen file and is excluded above.
- No run results are recorded because none were captured: this arm has no logged dev run, no accuracy numbers and no
  parameter-change history. The malloy arm logs run1 5/4/4 and a max_tokens raise; there is no equivalent evidence for
  the decomp arm, so none is claimed here.
- Chain-of-thought for the gold specs is not recoverable from mtimes. gold-specs.json carries only its own _readme
  claim (plans written from the question text plus the views.sql column comments, never from model output); mtime alone
  cannot confirm that, so treat the Path B provenance claim for this arm as asserted, not evidenced.
