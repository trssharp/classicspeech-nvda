# ClassicSpeech v4 Position Announcements: Per-Profile Defaults

## User-facing location

`Preferences > ClassicSpeech > Verbosity > Position announcements`

Choices map directly to:

- **Off** → `POSITION_MODE_OFF` (`"off"`)
- **Announce only first item** → `POSITION_MODE_FIRST` (`"first"`)
- **Announce on every move** → `POSITION_MODE_EACH` (`"each"`)

The accessible choice name is `Position announcements` in `_speech_core/settings/verbosity_panel.py`.

## Important architecture distinction

The basic `position` token answers whether position text can exist in a formatted sequence. It is intentionally forced available by profile normalization so the dedicated position filter can make the semantic decision. Turning the token off is **not** a reliable way to suppress runtime position announcements.

Runtime behavior is owned by:

- `_speech_core/settings/profile_config.py`: persisted per-profile `profileBehaviorData[profileName].positionMode` and live application;
- `_speech_core/base_processor/position_mode.py`: `PositionModeFilter`, which reads `classicSpeech.positionMode` after profile application and suppresses/repeats position tokens.

## Default contract

Use profile-specific fallback defaults, rather than one `each` fallback for every profile:

```python
Beginner: POSITION_MODE_EACH
Intermediate: POSITION_MODE_FIRST
Advanced: POSITION_MODE_OFF
```

Implement this with a profile-name mapping in `_default_profile_behavior(profile_name)` and call it from `_get_profile_behavior(profile_name)`. Existing saved `profileBehaviorData` entries remain authoritative; the mapping governs clean/new configurations and profiles with no explicit override.

## Verification

1. Compile `profile_config.py`, `verbosity.py`, and position-mode code.
2. Assert the profile-default mapping names exactly map to `each`, `first`, and `off`.
3. Run every `tests/*harness.py` script.
4. Check active `nvda.ini` `[[profileBehaviorData]]` separately: it may already contain intentional overrides.
5. Deploy the complete scratchpad tree, remove caches, compile runtime files, and verify source/runtime equality.
