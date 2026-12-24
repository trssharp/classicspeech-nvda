# ClassicSpeech list-item state ordering notes

Use this when changing ClassicSpeech v2 list/list-view item selected/not-selected speech.

## Durable lesson

Do not reason about `selected` / `not selected` placement only from isolated semantic tokens. For Windows list views, NVDA/ClassicSpeech may receive merged focus speech shaped like:

```text
Items View list view not selected $Recycle.Bin 1 of 32
```

The target for NVDA-native/default behavior is:

```text
Items View list view $Recycle.Bin not selected 1 of 32
```

ClassicSpeech should not expose a separate list-item state position setting. The token editor owns placement of `state` relative to `value`; the Text Processing panel only owns which selected/not-selected words survive.

If Tim wants `state` before `value`, use token editor order such as `name role state value`. If he wants NVDA-like value before state, use `name role value state`. Keep this relative to the item value/text, not the container/list-view role prefix.

## NVDA master source check

Before inventing a ClassicSpeech ordering rule, inspect NVDA master:

```text
source/speech/speech.py:getPropertiesSpeech
```

NVDA appends object properties in this order:

1. name
2. role / roleText
3. value
4. states via `controlTypes.processAndLabelStates(...)`
5. position, e.g. `{number} of {total}`

So native NVDA object speech is value before state for this class of output.

## State-only selection changes

NVDA native object focus speech uses value before state, but state-change events are different. In `source/NVDAObjects/__init__.py`, `event_stateChange` calls:

```python
speech.speakObjectProperties(self, states=True, reason=controlTypes.OutputReason.CHANGE)
```

That means pressing Space to select/unselect a focused list item may deliver only `selected` or `not selected`, without the item name/value. If ClassicSpeech is configured to speak only `not selected`, a `selected` state-only change becomes silent after filtering.

For ClassicSpeech, keep normal focus/order behavior under the token editor, but add a narrow state-only selection fix: when focus is an item-like object, the speech sequence contains selected/not-selected state, and it contains no name/value/role, prepend the focused object's `name` or `value` as the item value before applying list-item state filtering. Expected outcomes with "Say not selected":

```text
selected      -> DSpeech
not selected  -> DSpeech not selected
```

This preserves the reporting preference while ensuring the item value is always spoken during selection toggles.

## Harness pattern

Add both layers of coverage:

1. A small semantic-token test for the cleanup helper.
2. A full `BaseSpeechProcessor.process(...)` test using the live-log-shaped string sequence.
3. A state-only selection-change test where the input is only `selected` or `not selected`, focus has an item name, and the output still includes that item value.

Example assertion shape:

```python
sequence = ["Items View", "list view", "not selected", "$Recycle.Bin", "1 of 32"]
processor.process(sequence)
text_items = [item for item in sequence if isinstance(item, str)]
assert " ".join(text_items) == "Items View list view $Recycle.Bin not selected 1 of 32"
```

Use joined text for this regression if the formatter legitimately combines adjacent name/value fragments; the user-facing speech order is what matters.

## Pitfalls

- A helper-level test can pass while the real processor path still fails, because classification, token policy, formatter ordering, and stable sort behavior interact.
- If `state` and `value` share the same formatter order index, Python's stable sort preserves the original incoming order. For a live input where state arrives before value, that still speaks `not selected $Recycle.Bin`. Use the native/default path to keep state after the item value, and use the Before-item override only when deliberately swapping state before value.
- Do not let the token editor own this special case globally. Keep it narrow: selected/not-selected state attachment for item-like focus speech.
- If testing a settings combo change with NVDA and screen-reader keyboard interaction, ensure the panel live-applies the changed combo value; binding only `EVT_COMBOBOX` may miss some value-change paths depending on wx/control behavior, so consider `EVT_TEXT` as well when appropriate.

## Simplification guidance

If the goal is to match NVDA native, expose `NVDA native` as the default plus one explicit `Before item` override. Treat legacy stored `after` values as aliases to `native` for compatibility. Add extra modes only when the user confirms they are needed.
