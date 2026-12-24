# ClassicSpeech v3: regrouping scattered NVDA Advanced settings

Use this reference when auditing native NVDA settings for ClassicSpeech v3 wrappers. NVDA stores related behavior across Document Formatting, Advanced, Keyboard, Braille, Annotations, Speech, and Virtual Buffers. For ClassicSpeech, preserve native config semantics and controls, but group settings by what the user is trying to configure.

## Wrapper decisions

### Document Reading / Proofing

- `documentFormatting.reportTransparentColor`
  - Put immediately after Colors.
  - Native label: `Report transparent color values`.
  - Default false.
  - Disable when `reportColor` / Colors is unchecked.
  - It affects color naming in documents, browse mode, and other formatted text whenever NVDA receives alpha/transparency data; it is not web-only.
- `documentFormatting.indentToneDuration`
  - Current NVDA master location: Document Formatting > Pages and spacing, after Ignore blank lines and before Paragraph indentation.
  - Added to NVDA master on 2026-07-09; absent from released NVDA 2026.1.1.
  - Defer until it appears in a released NVDA version supported by ClassicSpeech; do not expose master-only settings accidentally.

### Web / Browse Mode > Web Element Reporting

- `annotations.reportDetails`
  - Native label: `Report 'has details' for structured annotations`.
  - Reports structured annotation availability/roles; NVDA+d can retrieve a details summary.
- `annotations.reportAriaDescription`
  - Native label: `Report aria-description always`.
  - Applies to focus, quick navigation, caret/browse speech, and braille.
- `braille.reportLiveRegions`
  - Native `FeatureFlagCombo`, default behavior enabled.
  - Clearly label/group as Braille; it does not replace speech live-region reporting.

### Web / Browse Mode > Browse Mode

- `virtualBuffers.loadChromiumVBufOnBusyState`
  - Native `FeatureFlagCombo`, default behavior enabled.
  - When enabled, Chromium can load a virtual buffer while the accessibility document remains Busy. When disabled, Busy prevents virtual-buffer loading.

### Leave in NVDA Advanced

- `speech.trimLeadingSilence`
  - Audio latency optimization, not verbosity.
  - NVDA's speech WavePlayer trims silent PCM samples from the beginning of speech chunks; ordinary sounds are unaffected.
  - Intentional leading `BreakCommand` pauses are preserved.
  - Changing it resets the synth/audio path.

## Expired-focus cancellation overlap

Native `featureFlag.cancelExpiredFocusSpeech` is narrow: NVDA discards/cancels speech from focus events that became obsolete.

ClassicSpeech `classicSpeech.preventAutomaticSpeechInterrupt` is broader. It queues/suppresses automatic focus, foreground, and API interruptions; suppresses selected `cancelSpeech` calls; downgrades NOW priority; and directly forces `speech.manager._shouldCancelExpiredFocusEvents()` false while enabled.

Therefore:

- The native option is a subset, not a complete duplicate.
- Do not expose both controls independently: ClassicSpeech would override native Yes while its broader option is enabled.
- Keep the ClassicSpeech Misc feature and document that expired-focus cancellation is included.
- Consider clearer wording later because `Prevent speech from being interrupted` understates the breadth of the feature.

## Web / Browse Mode dialog implementation lessons

### `CustomCheckListBox` dirty-state and accessibility

- Bind item toggles to `wx.EVT_CHECKLISTBOX`, not `wx.EVT_LIST_ITEM_ACTIVATED` or `wx.EVT_CHECKBOX`.
- The change handler must call `evt.Skip()` before/while applying the live setting so `CustomCheckListBox.notifyIAccessible` also receives the event and emits its state-change notification.
- A source-string assertion is insufficient. Add a behavioral regression test that invokes the real dialog handler with a checklist event, verifies `Skip()`, confirms `browseModeTouchNavigationElements` changes, and confirms Apply becomes visible/enabled.
- Exercise Cancel restoration and Apply snapshot recapture. A checked item changing on screen without dirtying the dialog is a live bug even if config helper tests pass.

### Native `FeatureFlagCombo` wrappers

- Construct the native control with `keyPath`, `conf=config.conf`, and `onChoiceEventHandler` rather than recreating Default/Enabled/Disabled strings in a raw `wx.Choice`.
- During the dialog's live apply, call `saveCurrentValueToConf()` for each feature-flag combo before recapturing an Apply snapshot.
- Snapshot and restore feature-flag values with `copy.deepcopy`; do not coerce them to `bool`, because live NVDA config values carry enum/default-behavior semantics and the native control may persist an enum name through ConfigObj.
- For outside-NVDA harnesses, a simple sentinel such as `"DEFAULT"` is acceptable only as a fixture. Production code must pass the live NVDA config object to `FeatureFlagCombo`.

### Full dialog harness shape

A settings-wrapper harness should cover every control family used by the dialog:

1. ordinary checkboxes;
2. spin controls through `EVT_TEXT`;
3. `CustomCheckListBox` through `EVT_CHECKLISTBOX` and `evt.Skip()`;
4. native `FeatureFlagCombo` save behavior;
5. all affected config sections, not only `documentFormatting` / `virtualBuffers`;
6. dirty/Apply visibility;
7. Apply recapture, Cancel restore, OK/close semantics;
8. source checks for native labels, key paths, and accessible grouping.

When a file has mixed CRLF/LF endings, fuzzy patches can consume an adjacent line. After every multi-line edit, re-read the surrounding block and verify that nearby controls were not dropped. If necessary, do one controlled whole-file normalization/rewrite with unique replacement-count assertions, then compile immediately.

## Verified v3/v02 grouping outcome

- Document Reading / Proofing: `reportTransparentColor` directly follows Colors, defaults false, is disabled when Colors is off, and retains its checked value while disabled.
- Web Element Reporting: `annotations.reportDetails`, `annotations.reportAriaDescription`, and clearly labeled Braille `reportLiveRegions`.
- Browse Mode: `virtualBuffers.loadChromiumVBufOnBusyState`.
- Touch Navigation Elements: correct checklist event plus behavioral Apply/Cancel coverage.
- Keep `indentToneDuration` deferred until released NVDA support.
- Keep speech-audio leading-silence trimming in NVDA Advanced.
- Keep the native expired-focus feature flag out of ClassicSpeech while the broader interrupt-protection feature overrides that path.

## Workflow rules

1. Compare config keys and consumers, not only the native GUI panel where NVDA happens to place them.
2. Check whether a key exists in the user's released NVDA before wrapping a setting found in master.
3. Preserve native labels, control classes, defaults, feature-flag behavior, dependencies, and Apply/OK/Cancel semantics.
4. Group by user task in ClassicSpeech: document/proofing, web reporting, browse behavior, braille, or audio-engine internals.
5. Avoid duplicate controls when one ClassicSpeech feature overrides or supersets a native option.
6. Build behavioral dialog tests before adding more controls; source inspection alone cannot prove event/dirty-state behavior.
7. Compile and run the complete ClassicSpeech harness suite before scratchpad deployment, then compare the deployed runtime tree byte-for-byte (excluding caches) and verify NVDA's log contains both ClassicSpeech load and NVDA initialization lines.
