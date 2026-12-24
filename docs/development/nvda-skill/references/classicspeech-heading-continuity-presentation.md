# ClassicSpeech Browse Mode heading-continuity presentation

## Product boundary

Do **not** send this through ClassicSpeech’s ordinary speech-sequence filter: Browse Mode text is intentionally bypassed. Do not mutate virtual-buffer text/XML, offsets, selection, copy data, Quick Nav, braille, or buffer storage.

The narrow request is: on Browse Mode **caret line** movement, announce a heading on its first rendered line but not on wrapped continuation lines. Preserve first lines, adjacent same-level headings, Quick Nav, focus, Review, Say All, and braille.

## Source-backed diagnosis

For Firefox and Chromium/Edge on the IA2 virtual-buffer route, the repeated `heading level N` is structural **control-field** presentation, not the `heading-level` format-field branch.

- `speech.speech.getTextInfoSpeech` compares the current control-field stack with `SpeakTextInfoState.controlFieldStackCache` using stable control `uniqueID`s.
- It emits `fieldType="start_addedToControlFieldStack"` when entering a new control and `fieldType="start_inControlFieldStack"` when the stack identifies the same control on the next rendered line.
- Heading controls carry `role == controlTypes.Role.HEADING` plus `level`.
- Generic single-line-control presentation intentionally repeats on `start_inControlFieldStack`; that is the continuation announcement.

Numeric heading-level comparison, private range lookup, and changing `initialFormat` are not valid fixes for this IA2 case: they cannot reliably distinguish a same-level adjacent heading from a continuation and may miss the structural route entirely.

## Critical Python binding trap

`TextInfo.getControlFieldSpeech` performs a late `import speech` and calls **`speech.getControlFieldSpeech`** — the public package attribute.

`from speech import speech as speech_impl` gives the implementation submodule, but assigning `speech_impl.getControlFieldSpeech = wrapper` does **not** replace the package binding that TextInfo resolves. A patch can load cleanly, static tests can pass against a single mock object, and the live log can show no wrapper trace while native heading speech continues.

Model the two bindings in the harness and patch them separately:

1. `speech.speech.getTextInfoSpeech`: establishes the scoped context.
2. Public `speech.getControlFieldSpeech`: filters the structural control sequence reached by `TextInfo`.

Add startup diagnostics before live testing: installation, eligible caret-line scope entry, and suppression. An absent installation/scope trace is evidence about the actual call path, not a reason to add speech-text heuristics.

## Safe ClassicSpeech runtime-patch design

Use a private, opt-in, version-guarded paired wrapper.

1. Wrap `speech.speech.getTextInfoSpeech` with an exception-safe `ContextVar` scope only when all are true:
   - feature enabled;
   - current focused, ready virtual buffer;
   - `reason == OutputReason.CARET`;
   - `unit == textInfos.UNIT_LINE`.
2. Wrap public `speech.getControlFieldSpeech`. While that scope is active, return `[]` only when:
   - `fieldType == "start_inControlFieldStack"`; and
   - `attrs["role"] == controlTypes.Role.HEADING`.

This relies on NVDA’s own same-control proof. First heading lines and distinct adjacent headings use `start_addedToControlFieldStack`, so they remain native. Return the original result for every nonmatching call. Preserve caches; this is presentation-only.

Restore both bindings by wrapper identity on plugin termination. Fail closed if required private callables are absent or another runtime owner holds the marker. Do not patch `getFormatFieldSpeech` for this IA2 web behavior. Chromium UIA has its own semantic-heading route and must remain untouched.

## Required regression and live gates

- Default-off configuration and normalized persistence.
- Model distinct implementation/public speech bindings in the harness.
- Disabled, unready, stale, paragraph, Say All, Quick Nav, focus, and Review paths remain native.
- First heading line (`start_added`) is spoken.
- Same-heading continuation (`start_in`) suppresses only heading presentation.
- A distinct same-level heading (`start_added`) is spoken.
- Wrapper unload/reload restores only its own identities.
- Compile changed add-on files; run focused heading/settings/NVDA-master harnesses and the full local suite.
- Deploy only with explicit approval, timestamped Scratchpad backup, deployed compilation, and source/runtime hash comparison.
- Never restart NVDA automatically. Live-validate in Firefox and Chromium/Edge on the released NVDA version; static tests do not prove audible behavior.
