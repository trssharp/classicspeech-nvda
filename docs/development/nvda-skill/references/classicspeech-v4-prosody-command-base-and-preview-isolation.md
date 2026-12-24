# ClassicSpeech v4 Prosody Command Base and Preview Isolation

## Trigger

Use this note when Voice Profile routing inserts NVDA `RateCommand`, `PitchCommand`, or `VolumeCommand` around semantic tokens, especially when a live test says a profile works after **Apply** but not in **Preview**, or rate/pitch appears reversed or inconsistent.

## Non-negotiable command contract

NVDA `BaseProsodyCommand` offsets are relative to the saved active synth configuration:

```python
config.conf["speech"][synth.name][setting]
```

They are **not** relative to a driver property that Preview may have temporarily changed. Build a profile command as:

```text
offset = resolved_profile_target - saved_NVDA_synth_value
```

If the configured value cannot be safely read or is non-numeric, emit no command. Do not fall back to the transient driver value: that recreates Preview-only rate/pitch errors.

## Storage and routing

Voice Profile records may be either legacy flat mappings or editable records:

```python
{"baseline": {...}, "overrides": {...}}
```

Resolve `baseline`, then overlay `overrides`, before choosing sequence-safe scalar settings. Preserve flat-record compatibility.

Ordinary automatic routing is sequence-only: emit only commands the active synth advertises and place a default reset immediately after the owned semantic token. Never mutate driver attributes for normal routed speech.

## Preview isolation

The explicit Voice Profile Preview transaction directly applies its working snapshot to the captured driver and restores it afterward. Its one `speech.speak` request must **not** also be wrapped by the last persisted Focus/System route.

Use a narrow context-local suppression around the synchronous preview queue operation:

```python
with suppress_profile_prosody_routing():
    preview_controller.start()  # synchronously calls speech.speak
```

The guard must end immediately after queuing the preview; it is not a global feature disable and must not suppress later ordinary Focus/System speech.

## How to interpret Apply behavior

Voice Profile controls should edit only a working snapshot. `Apply` persists the profile data; it should not assign the synth's global Rate/Pitch/Volume properties. After Apply, ordinary routed speech audibly changes because it now reads the persisted profile and emits commands. This is distinct from changing the global NVDA synth slider.

## Regression coverage

Add focused harness coverage before implementation:

1. **Configured-base test:** saved config and temporary live driver values differ. Assert command offsets use saved config, not live values.
2. **Preview isolation test:** a persisted route exists; within the one-shot suppression context Preview text receives no stale profile command, while the immediately following ordinary token still receives its route.
3. **Nested record test:** `baseline + overrides` resolves with overrides winning, for both Focus and System route categories.
4. Assert routing never assigns a driver property.

## Live investigation discipline

Read the active NVDA log and identify the actual synth used in the user's test before attributing behavior to a driver. A command appearing in ClassicSpeech debug output proves emission, not driver support or audible result. Keep synth-driver changes separate from ClassicSpeech routing changes unless the user explicitly asks for both.

## Deployment

After all harnesses pass, back up only the changed scratchpad runtime files under a timestamped directory, copy the verified files, and SHA-verify source/runtime equality. State that an installed-NVDA restart or reload is required before a live retest.
