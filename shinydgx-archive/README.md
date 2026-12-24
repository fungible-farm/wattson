# shinyDGX archive: on-hold wattson / powermcp project (2026-12-24)

Backup taken before removing this project from shinyDGX (DEC-036: inference only).
The project is on hold. Nothing here is deleted from git; images are removed from the node.

- `quadlets/` : `granite42-vllm.container`, `llama-vllm-27b.container` (existed only on shinyDGX)
- `powermcp-pandapower/` : the one script and the layer history of `localhost/powermcp-pandapower:local` (no Containerfile survived)
- `image-inventory.tsv`, `container-inventory.tsv` : what was removed
- 7 local branches with 35 unpushed commits are preserved as `backup/shinydgx-20261224-src/<name>`.
  They do NOT merge cleanly together (conflict in `scripts/ontology_eval/adapter_arm1.py`), so they are
  kept as separate refs and not merged here. `eval/e` is an ancestor of the other six.
