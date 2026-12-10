# Preview-style queue transactions for ClassicSpeech Voice Profiles

## When to use this note

Use this when a Voice Profile Preview reliably switches a synth voice/variant, but automatic category speech does not—especially with stateful legacy drivers such as IBM TTS / Eloquence-family drivers.

## Key distinction

Preview and automatic routing are not interchangeable:

- **Preview** captures advertised driver values, sets `voice` first, directly applies every snapshot setting in advertised driver order, retains that state through an indexed utterance, then restores the complete native snapshot.
- The earlier **automatic overlay** pushed a temporary NVDA config profile and relied on NVDA `loadSettings(onlyChanged=True)` at a `ConfigProfileTriggerCommand` boundary.

A driver can report that its Variant property changed while the audible engine personality did not change equivalently to Preview. The property may be cached rather than an independent native-engine readback.

## Safe automatic design

Do not invoke the asynchronous Preview controller for ordinary routing. Instead, use NVDA's queue-safe `ConfigProfileTriggerCommand` boundary to run a serialized direct-setting transaction:

1. Capture all supported, public driver settings at trigger entry.
2. Enter the same-synth config overlay (for NVDA config consistency).
3. Apply the entire resolved profile snapshot directly to the existing driver: `voice` first, then the remaining advertised settings in driver order.
4. Allow NVDA to speak the owned sequence.
5. On trigger exit, restore the complete captured snapshot (voice first, then remaining settings), then exit the overlay.
6. If direct application fails, restore any partial state and unwind the overlay before re-raising.

This must be exercised through a fake driver harness before live testing. The fake should model voice-dependent defaults and assert that enter applies the complete profile while exit restores all original values.

## System position/hotkey pitfall

ClassicSpeech formatter routes can have two independent mechanisms:

- Whole-sequence `wrap_profile_sequence(...)` supports full active-synth settings including Variant.
- Legacy token-level helpers returning `RateCommand`, `PitchCommand`, and `VolumeCommand` support prosody only.

Position/hotkey System reports can accidentally remain on the legacy token-level route even while whole System notifications use a full profile overlay. Add a regression that proves position/hotkey reports receive the **System full-profile trigger**, and remove/replace the legacy prosody-only injection only after updating expected sequence-shape tests.

Preserve precedence:

1. Explicit System-notification scope owns System output.
2. Recognized navigator-object speech owns Review output, including its position/hotkey tokens.
3. Generic formatter position/hotkey reports need an explicit documented ownership rule; do not silently broaden System Voice without a test and live confirmation.

## Live diagnostics

Debug-gated logs should distinguish:

- profile trigger enter/exit and profile ID;
- requested versus effective config setting values before/after overlay;
- queued post-reload driver property observation;
- errors while entering/exiting triggers.

Interpret driver property logs cautiously: for IBM TTS, `variant` is a cached `_variant` field; its setter calls the native `eciCopyVoice` API, but the getter alone does not prove audible engine output.
