# Firefox Gecko root recreation and limited Busy presentation

Use after a live NVDA log shows Firefox appears to announce a title/document/busy report twice during one page load.

## Diagnose before changing speech

Do not assume duplicate speech from one stable document. In the 2026-07-21 evidence, each apparent second report followed:

1. Multiple `Gecko_ia2.__contains__` failures with `CO_E_OBJNOTCONNECTED`.
2. NVDA determining the old Gecko root is no longer alive and terminating that tree interceptor.
3. A new Firefox accessibility root and Gecko virtual buffer being created.
4. The new focused buffer correctly doing its own initial Browse Mode report.

A disconnected Firefox COM proxy is not a retriable lookup miss. Firefox document IDs can be reused; retaining/retrying a dead root can lead to malformed virtual-buffer trees, hangs, or crashes. Do not use timer retries, title/URL/text dedupe, or generic VirtualBuffer changes.

Relevant NVDA source:

- `source/virtualBuffers/gecko_ia2.py`: `Gecko_ia2.__contains__`, liveness logic, and state-change termination.
- `source/treeInterceptorHandler.py`: dead-interceptor lookup/removal/replacement.
- `source/virtualBuffers/__init__.py`: new focused buffer initial reporting path.
- `source/browseMode.py`: initial fake focus, caret setup, focus-mode/Say All, root report, and initial-line speech.

Mozilla bug 1817349 tracks the missing reliable Firefox document-destroy lifecycle signal. Prefer an upstream lifecycle/generation solution over local stale-root retention.

## Strict gate for any Gecko report dedupe

Only consider a default-disabled Firefox/Gecko core experiment after diagnostics prove both root reports are for the same live:

- Gecko tree interceptor,
- VBuf handle,
- authoritative document/load generation,
- and later invocation has no required caret, focus-mode, Say All, braille, or vision work.

The observed run did not satisfy this gate.

## Limited opt-in Busy-token presentation option

A separate, partial policy may be safe if explicitly requested: in a direct native `OutputReason.FOCUS` report for the focused Gecko root while it is loading/unready in Browse Mode, render a presentation copy of states with only `State.BUSY` omitted.

Requirements:

- Default-disabled experimental Gecko-only NVDA-core feature flag.
- Preserve the full real speech-state cache; remove Busy only after cache update for rendering.
- Preserve title/name, document role, all other states, native event dispatch, caret setup, Browse/Focus mode, Say All, braille, and vision.
- Fail closed for non-Gecko, Chromium, non-root, non-focus, ready buffers, pass-through, absent Busy, and dead objects.

This cannot remove the ordinary post-load Browse Mode root report (`isLoading` is false there), later Busy state changes, duplicate reports, or the outer `Mozilla Firefox, busy` frame report. Never represent it as a full solution to Firefox Busy chatter.
