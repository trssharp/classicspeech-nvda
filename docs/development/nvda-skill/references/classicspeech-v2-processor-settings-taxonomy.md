# ClassicSpeech v2 processor/settings taxonomy

Session source: review of `v2/v01/text.txt`, which captures JAWS Text Processing options, compared with current NVDA master config and settings dialog structure.

## Core lesson

Do not copy JAWS' Text Processing group as one ClassicSpeech processor. JAWS mixes text transformation, number/date parsing, object state ordering, document formatting, proofing, web annotations, braille presentation, and voice/language behavior in one bucket. ClassicSpeech v2 should use it as an option inventory, then split by user-facing purpose and processor ownership.

## V2 scope decision

Voice/language behavior is out of scope for ClassicSpeech v2. Do not build v2 settings or processors around:

- automatic language switching,
- dialect switching,
- report language changes,
- unsupported-language behavior,
- RTL/language detection,
- keyboard language detection,
- synthesizer voice switching.

Leave these as native NVDA settings for now; revisit in v3 voice profiles.

## Recommended v2 grouping

1. Text processor (`processors/text.py` later)
   - Literal text transformations only: repeated character filtering, mixed-case splitting (`SayAll` -> `Say All`), alphanumeric spelling policy, and maybe literal newline handling if NVDA emits newline text in a speech sequence.
   - Rule: text in, text out. Keep it small and testable.

2. Numbers/dates processor (`processors/numbers.py` later)
   - Keep separate from text: numeric date interpretation, locale date rules, number reading mode, currency recognition, long digit threshold, dash-containing numbers, dollars/cents.

3. Core UI/object verbosity
   - Existing ClassicSpeech strong area: name/role/value/state/position/hotkey ordering, list item selected/not selected behavior, state-first/window-type-first/window-state-first policies.
   - This is semantic token ordering, not text mutation.

4. Document/proofing processor
   - Spelling, grammar/proofing, comments, editor revisions, line indentation, line numbers, pages, paragraph indentation.
   - Where possible, wrap NVDA `documentFormatting` settings rather than reimplementing.

5. Web semantics processor
   - Suggested/inserted/deleted/marked/highlighted/strikethrough/comment/live-region-style behavior, plus web/document elements such as headings, links, link type, landmarks/regions, articles, block quotes, figures, clickable.
   - Many of these are already surfaced by NVDA roles/config; ClassicSpeech should present them more cleanly and customize speech only where needed.

## Wrap NVDA settings when possible

ClassicSpeech can present a cleaner UI while using NVDA as backend for duplicates:

- `config.conf["documentFormatting"]["reportComments"]`
- `reportRevisions`, `reportHighlight`, `reportSpellingErrors2`, `reportLineIndentation`, etc.
- `config.conf["presentation"]["reportDynamicContentChanges"]` for live-region/dynamic changes if used later.
- `config.conf["speech"]` settings should generally remain native in v2 unless a future voice-profile design needs them.

Use a settings model that can expose both ClassicSpeech-owned options and NVDA-backed proxy options, so the UI can be clean without duplicating NVDA logic.

## Mapping examples from `text.txt`

- Filter Repeated Characters -> Text processor, ClassicSpeech-owned.
- Mixed Case Processing -> Text processor, ClassicSpeech-owned.
- Spell Alphanumeric Data -> Text processor, ClassicSpeech-owned.
- Indicate New Lines -> Text processor only for literal newline tokens; avoid interfering with NVDA navigation.
- Numeric Date / Number / Currency processing -> Numbers/dates processor.
- List Item / Say Item State First / Say Window Type First / Say Window State First -> Core UI/object verbosity.
- Comment / Strikethrough / Inserted / Deleted / Marked / Suggested Text -> Web/document semantics, not text.
- Spelling/grammar/proofing counts -> Document/proofing, wrap NVDA where possible.
- Braille underline/control-character options -> Not a speech text processor.
- Voice/language/dialect/RTL options -> Defer to v3 voice profiles.

## Pitfall

NVDA's Document Formatting panel is large because it groups by internal data source (`TextInfo`, browse mode fields, `documentFormatting` config), not by user mental model. ClassicSpeech should avoid reproducing that bloat. Organize by user intent and processor ownership instead.
