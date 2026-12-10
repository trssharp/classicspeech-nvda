# ClassicSpeech cleanup and archival boundaries

Use this when reducing an experimental ClassicSpeech branch to supported, maintainable source without changing the NVDA baseline.

## Verify before removal

1. Search the complete repository, excluding `.git` only, for the target module name and its public symbols. Include Python, tests, packaging scripts, documentation, and build metadata.
2. Do not infer that a module is unused from a missing import alone. Check whether packaging includes whole directories and whether tests or documentation invoke it.
3. If no dependency remains, remove the module and its compiled cache artifacts. Record the audit result in the repository guide and current roadmap status.
4. Never delete a module merely because it is experimental if it has active dependents; first remove or replace those dependents in the same scoped change.

## Retiring unproven NVDA experiments

- Do not present a harness or source-level wrapper as proof of live Browse Mode behavior.
- When an experiment lacks a supported add-on API path or fails live validation, remove its runtime install/uninstall wiring, configuration schema/helpers, settings controls, focused harness, and stale generated caches together.
- Restore unrelated production files to their baseline rather than leaving unavailable controls, disabled checkboxes, or speculative claims in the active UI.
- Preserve the architectural conclusion in concise documentation. For virtual buffers, distinguish additive page-ready/lifecycle behavior from mutation, synthetic structural lines, caret/selection changes, or replacement of native Browse Mode presentation. The latter need an explicitly approved NVDA-core design.

## Tooltip scope

Tooltip timing may be unavailable as a fully orderable/timed semantic token when NVDA's speech routes do not provide stable provenance or timing. In that case, leave behavior unchanged and document the intentional limit; do not introduce a partially reliable timing control.

## Documentation consolidation

Keep one current roadmap-status document that states the present boundary and points to historical plans. Mark old plans as historical context rather than live instructions. Preserve rationale and research, but remove any wording that could be mistaken for an active implementation authorization.

## Validation gate

Run the entire project harness suite after each independently meaningful cleanup scope, not only once at the end. Then run compilation, `git diff --check`, and a final stale-reference scan. Static gates do not replace live NVDA validation when behavior is changed.
