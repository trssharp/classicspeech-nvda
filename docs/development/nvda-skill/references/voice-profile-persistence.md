# NVDA add-on Voice Profile persistence

## Symptom
A Voice Profiles dialog can appear to retain category settings during the current NVDA session, but after a configuration reload/restart only categories whose controls were recently changed seem to route correctly.

## Root cause to check
`config.conf.save()` may run successfully while ConfigObj silently drops the registry. This happens when a dynamic nested value (synth ID → profile ID → baseline/overrides → arbitrary driver settings) is stored in an empty config-spec section. A log line such as `Base configuration saved` is not proof that the nested data survived.

## Durable pattern
- Store arbitrary profile registries as a single schema-approved JSON string (for example, `voiceProfileData = string(default='{}')`).
- Decode at the dialog/store boundary and at the speech-router read boundary. Retain a temporary dict-read compatibility path for a live session during migration.
- Encode with JSON immediately before `config.conf.save()`.
- The config schema, writer, and router must be changed together.
- On opening a Voice Profiles transaction, materialize all editable category records. One Apply/OK must save a complete profile set; category existence must not depend on a slider callback.

## Transaction behavior
- Apply: write all category records and call NVDA config save.
- OK: Apply then close only if saving succeeded.
- Cancel: restore only to the most recently committed snapshot.
- Leaving an editable category may expose Apply, but must never mutate live synth settings.

## Verification
1. Assert the config spec declares the JSON string key.
2. Assert Apply calls NVDA's config save mechanism.
3. Round-trip all editable categories through encoded persisted data and verify independent values.
4. Verify router decodes the persisted registry and applies prosody from it after a simulated reload.
5. Inspect actual `nvda.ini` after a live Apply; do not rely only on `Base configuration saved` logs.
