# ClassicSpeech v4/v01 Voice Profiles: native synth UI and focus pitfalls

## Active layout

- Active source: `<USER_HOME>\Documents\development\nvda development\nvda verbosity addon\v4\v01`
- `v3/v02` remains parked; flat `v4` is retained as the pre-v01 source copy.
- Runtime deployment target: `<USER_HOME>\AppData\Roaming\nvda\scratchpad\globalPlugins`.

## Synth setting discovery

Build profile controls from `driver.supportedSettings`, not a fixed list. For a choice `setting.id`, match NVDA AutoSettings' primary lookup:

```python
available{setting.id.capitalize()}s
```

Also accept a camel-case-preserving compatibility spelling and setting-owned public metadata such as `choices`, `options`, or `availableValues`. This is required for third-party drivers such as IBM TTS, whose `pauseMode` / `sampleRate` choices must be retained as native combo boxes. Do not hard-code IBM TTS labels.

Numeric settings must match NVDA `AutoSettingsMixin`: `nvdaControls.EnhancedInputSlider`, `minVal`, `maxVal`, `minStep` as line size, `largeStep` as page size, and `wx.EVT_SLIDER`.

## Read-only profile tab traversal

A `wx.lib.scrolledpanel.ScrolledPanel` containing only explanatory static text can remain a tab stop even after `SetCanFocus(False)`. For a read-only row such as **NVDA default voice**, remove `wx.TAB_TRAVERSAL` from its window style with `SetWindowStyleFlag`; restore the style before building editable controls. Add a harness assertion for both style transitions. This prevents Tab from landing on an empty scrolled panel.

## Validation

Run the focused voice-profile harness and the complete v4/v01 harness sweep. Before claiming delivery, deploy the verified `_speech_core` and `classicSpeech.py` to scratchpad with a timestamped backup and source/runtime comparison; live NVDA keyboard traversal remains the final proof.
