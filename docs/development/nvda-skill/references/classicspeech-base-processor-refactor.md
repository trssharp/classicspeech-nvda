# ClassicSpeech base processor refactor plan

Session-derived planning notes for `v2/v01/_speech_core/base_processor.py`.

## Problem

`_speech_core/base_processor.py` is central ClassicSpeech logic but is too large for Tim's under-1000-lines rule. At inspection it was about 1740 lines and mixed multiple responsibilities:

- focus/context detection;
- literal review / browse / Say All bypass guards;
- semantic token cleanup and role validation;
- safe NVDA object property extraction;
- query-memory and query-output building;
- position announcement mode;
- hotkey mode/type/format processing;
- default button token insertion;
- final `process()` pipeline orchestration.

## Preferred architecture

Keep `BaseSpeechProcessor` as the public facade/coordinator. Extract responsibility modules/classes rather than using many mixins. Mixins hide dependencies on `self` and make screen-reader navigation harder; composed helper classes make state ownership explicit.

Actual chosen package shape:

```text
v2/v01/_speech_core/base_processor/
  __init__.py
  engine.py
  context.py
  hotkeys.py
  position_mode.py
  object_tokens.py
  query_output.py
  literal_review.py
  semantic_cleanup.py
  default_button.py
```

`base_processor/` is the stable current core engine internals. `processors/` remains reserved for concrete current/future processor entry points (for example `processors/core_ui.py`) and new v2 spec processors, not helper junk-drawer code.

## Extraction order

1. `context.py` — lowest risk.
   - Move role/context constants and pure helpers: role normalization, accessible-label normalization, object role lookup, ancestor role checks, native menu context, role compatibility, focus context.
   - Keep wrapper methods in `BaseSpeechProcessor` temporarily for behavior-preserving review.
2. `hotkeys.py` — large, coherent feature area with existing harness coverage.
   - Move hotkey mode, context allowance, type filtering, splitting, formatting, and command stripping into a `HotkeyProcessor` helper.
3. `position_mode.py` — stateful but bounded.
   - Move position mode, object signature, position container signature, and apply-position filtering into a `PositionModeFilter` class.
4. `safe_object_tokens.py`.
   - Move safe `getattr` helpers and object-to-token builders. These are easy to test with fake NVDA objects.
5. `query_output.py`.
   - Move query memory and query output into a `QueryOutputBuilder` class that owns query-memory state.
6. `literal_review.py`.
   - Move spelling, compact accelerator, Say All/review callback, edit-document marker, and literal text review bypass guards. Do this after harness coverage is stronger because behavior is sensitive.
7. `semantic_cleanup.py`.
   - Move root menu role promotion, silent menu guard, role demotion/validation, native item state order restore, and item-name-to-value normalization.
8. `default_button.py`.
   - Move focused default button token insertion and default-token order helper.

## Target base_processor shape

After extraction, `BaseSpeechProcessor` should mostly say what happens, not how each feature works:

```python
class BaseSpeechProcessor:
    def __init__(self):
        self.verbosity = VerbosityManager()
        self.formatter = SpeechFormatter(self.verbosity)
        self.hotkeys = HotkeyProcessor()
        self.position_filter = PositionModeFilter()
        self.query_output = QueryOutputBuilder(self.formatter, self.verbosity)
        self.literal_review = LiteralReviewBypass()

    def process(self, speechSequence):
        if not self.should_process(speechSequence):
            return speechSequence
        context = get_focus_context()
        if self.literal_review.should_bypass(speechSequence, context):
            return speechSequence
        semantic_tokens = classify_tokens(...)
        semantic_tokens = clean_semantic_tokens(...)
        semantic_tokens = self.position_filter.apply(semantic_tokens)
        semantic_tokens = self.hotkeys.apply(...)
        semantic_tokens = insert_focused_default_button_token(semantic_tokens)
        return self.formatter.format(...)
```

## Verification after each small extraction

Run the harness and compile all relevant packages after every extraction:

```sh
python v2/v01/tests/classic_speech_core_harness.py && \
python -m py_compile \
  v2/v01/classicSpeech.py \
  v2/v01/_speech_core/*.py \
  v2/v01/_speech_core/processors/*.py \
  v2/v01/_speech_core/processors/helpers/*.py \
  v2/v01/_speech_core/settings/*.py \
  v2/v01/tests/classic_speech_core_harness.py
```

Also run the startup/import smoke test already in the harness. It should continue to instantiate and terminate `GlobalPlugin` cleanly.

## Testing opportunities while extracting

Add direct tests for each extracted area as it moves:

- hotkey mode/type/format combinations;
- position mode off/each/first behavior;
- query output using fake NVDA objects;
- literal review bypass for spelling, compact accelerators, Say All/review markers, and document text;
- semantic cleanup for role demotion, menu marker promotion, state order, and item-name normalization.
