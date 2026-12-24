# ClassicSpeech versus NVDA-core native speech changes

## Decision gate

Before beginning NVDA-core implementation, compiler setup, source builds, or a separate NVDA test copy for a ClassicSpeech request, state plainly that the requested behavior is native-core rather than add-on-owned and ask Tim whether he accepts that route. Do not assume a source branch or a second NVDA is acceptable merely because an NVDA-core design is technically safer.

Tim expects ordinary ClassicSpeech scratchpad deployment by default and does not want a forked/custom NVDA build for ClassicSpeech presentation features. For an opt-in Browse Mode/Page Orientation experiment, begin with a carefully version-guarded ClassicSpeech runtime wrapper after source research; do not present an NVDA-core fork as the recommended route. Mention a core route only if Tim independently asks for it. A local fetch/rebase of NVDA source is read-only with respect to GitHub and is appropriate for source verification. Never push NVDA or ClassicSpeech changes without explicit approval and state the remote/branch scope before pushing.

## Native title command formatting

- Inspect the actual command name: current NVDA uses `GlobalCommands.script_title`, not `script_reportTitle`. Execute its actual source in the harness so secure-window checks, app-name/No-title fallbacks and repeat behavior remain authoritative; native repeat counts >= 2 copy title only.
- For title-only optional presentation, prefer invocation-local function globals with small `api`/`ui` facades over replacing shared `ui.message`. Capture the object returned by the native foreground lookup and arm formatting only when the native repeat-count call returns zero, after its lock-screen guard. Do not look up the foreground twice or strip title text.
- Account for `ScriptableObject._gestureMap`: it caches function identities before plugins load. A class-method wrapper alone is inert for already-bound default gestures. Replace only entries whose value is the exact native function, and restore only entries still holding the owned wrapper; retain metadata and test reload plus later third-party patches.
- Query `GetWindowPlacement` using a private ctypes function pointer when NVDA winBindings lacks it. Treat a zero API return as unknown, not normal. Validate safely using owned hidden windows created without `WS_VISIBLE`, with initial normal/`WS_MAXIMIZE`/`WS_MINIMIZE` styles; never show/focus user windows or synthesize keys.

## Boundaries

- ClassicSpeech scratchpad safely owns add-on speech, settings, callbacks, diagnostics, and its own automatic Page Summary output.
- A scratchpad add-on cannot natively remove one structured Firefox `State.BUSY` token once it has become generic speech text without a core-level hook.
- Do not ship raw speech-text filtering, timing/title guessing, or handler blocking to suppress Firefox `busy` speech.
- A separate NVDA-core implementation is structurally cleaner for a private speech-presentation API, but it requires a test build; it must remain local unless Tim explicitly approves any upstream interaction.

## If Tim explicitly chooses a ClassicSpeech runtime patch

Treat it as a higher-risk, opt-in experimental add-on feature, not as a low-blast-radius alternative:

1. Start a separate ClassicSpeech branch from the published feature baseline. Keep diagnostics and any NVDA-core spike in separate local branches/worktrees.
2. Default off and label it as experimental/private-NVDA-API dependent.
3. Inspect both NVDA master and the released NVDA version actually running ClassicSpeech. Do not assume a private helper added in a local NVDA-core spike exists in released NVDA.
4. Version-guard and fail closed if expected NVDA APIs/signatures are absent.
5. For Page Orientation, patch only the identified shared post-backend `BrowseModeDocumentTreeInterceptor.event_treeInterceptor_gainFocus` seam and gate on current, ready Browse Mode state; do not browser-name-filter a common presentation policy, and never use generic final speech text globally.
6. If released NVDA lacks a structured presentation-state exclusion parameter, a runtime experiment may need a narrowly scoped formatter/control-field wrapper. Use a per-call, exception-safe, one-shot context scope; copy any state value before changing the emitted view and never mutate `obj.states` or `_speakObjectPropertiesCache`. Trace TextInfo delegation before patching: `textInfos.TextInfo.getControlFieldSpeech` imports the public `speech` package and calls `speech.getControlFieldSpeech`; patching only `speech.speech.getControlFieldSpeech` is inert. If a companion wrapper scopes `speech.speech.getTextInfoSpeech`, patch the public package callable for the delegated control-field function, restore both by identity, and add a harness with separate mock public and implementation modules. For Say All, also inspect its initialized handler: `_SayAllHandler` captures `getTextInfoSpeech` as `_getTextInfoSpeech`, so patching the module function after startup does not affect active Say All. Version-guard and identity-wrap that cached handler callback separately; test the handler path, normal text path, and non-clobbering restoration after a later wrapper is installed.
7. Treat nested/unrelated speech as a primary risk: the context must be cleared in `finally`, apply only to the intended focus-report call, and fall back to the original method on any unexpected API or state-access failure.
8. Preserve real state caches, focus/caret setup, braille, vision, Say All, and native handler ordering.
9. Restore every original method by identity in plugin `terminate()`; never overwrite a later patch from another add-on. Test plugin reload and disabled mode.
10. Validate with a harness for disabled/no-match/match, copied-state/cache preservation, one-shot cleanup, incompatible-signature failure, and reload restoration; then obtain explicit approval before scratchpad deployment.
11. Validate on the released NVDA version used by ClassicSpeech, not master alone, with Firefox on/off/reload cases and an Edge control case.

A runtime patch is technically possible but should be proposed only after the user accepts its maintenance risk; do not imply it is equivalent to ordinary scratchpad deployment.
