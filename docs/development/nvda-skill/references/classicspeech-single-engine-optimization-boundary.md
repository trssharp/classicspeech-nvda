# ClassicSpeech single-engine optimization boundary

Use when a proposed generic Voice Profile optimization is motivated by latency or behavior on only one legacy synthesizer.

## User-approved decision rule

Tim prioritizes preserving established Voice Profile behavior across the broad synth set over eliminating a tolerable delay on one old engine.

Before broad runtime redesign:

1. Reproduce and measure the issue on the named engine.
2. Verify whether other supported synths are already correct and responsive.
3. State the blast radius of changing generic queueing, restoration, or profile ownership.
4. Prefer leaving a tolerable single-engine limitation documented over destabilizing every synth.
5. Treat a cross-synth redesign as a separate experiment with an exact rollback, not as an assumed next step.
6. Require audible live validation on representative engines before retaining any generic transaction change; static harnesses and property traces are not enough.

## Stop and rollback signal

If a generic optimization makes message/profile voices fire strangely, changes completion behavior across otherwise working synths, or introduces per-utterance artifacts, restore the exact pre-experiment composed Scratchpad runtime and clean source branch before further research.

Preserve experiment backups for forensics, but do not keep the experimental runtime active merely because its internal traces look correct.
