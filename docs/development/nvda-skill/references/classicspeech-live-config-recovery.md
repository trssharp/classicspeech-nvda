# Live NVDA Configuration Recovery

Use when an add-on diagnostic or trial setting must be reverted after NVDA is already running, especially if `%APPDATA%/nvda/nvda.ini` contains long serialized values such as ClassicSpeech `voiceProfileData`.

## Prevention

- Do not fuzzy-patch, whole-file rewrite, or hand-edit long serialized config values.
- Prefer the add-on UI or NVDA's in-process configuration API.
- If a direct scalar edit is truly required, make a timestamped exact backup first; replace only a short unique setting; then re-read and validate the affected value before restart.

## Recovery when the on-disk file may be damaged but NVDA is still running

The current NVDA process normally retains the configuration it loaded at startup. Before restarting, use **NVDA+Control+Z** to open the Python Console and make the intended narrow in-memory change, then save through NVDA:

```python
import config; cs=config.conf["classicSpeech"]; cs["debugLogging"]=False; cs.pop("temporarySetting", None); config.conf.save()
```

- A returned value from `pop` is normal; a traceback is not.
- Confirm the `>>>` prompt returns with no traceback.
- Verify the written INI without exposing serialized voice data: parse the `voiceProfileData` JSON, confirm the changed scalar, and confirm the temporary key is absent.
- Only then restart NVDA. This restores the complete loaded in-memory configuration while applying the intended narrow rollback.

## Post-restart verification

1. Confirm the NVDA log shows the intended config directory and `ClassicSpeech loaded`.
2. Confirm the affected diagnostic setting is off and the temporary setting is absent on disk.
3. Separate any unrelated startup warning from the configuration recovery; do not treat a successful restart as proof that every scratchpad module is correctly packaged.
