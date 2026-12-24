# ClassicSpeech Advanced hook-loaded message

Use this note when adding Advanced-panel runtime/hook options for ClassicSpeech.

## User-facing pattern

Tim prefers runtime/hook behavior settings in the Advanced panel, not in text processing. For custom spoken messages, use the same accessible pattern as menu handling:

- checkbox to enable the behavior;
- edit field for the custom message;
- clear label text that works well with screen readers;
- off by default unless the user asks otherwise.

Example labels used successfully:

- `Speak a message when the speech hook loads`
- `Speech hook loaded message:`

## Config shape

For hook-loaded speech, the proven config keys are:

```python
"announceSpeechHookLoaded": "boolean(default=False)"
"speechHookLoadedMessage": "string(default='ClassicSpeech hook loaded')"
```

Put helpers in `advanced_config.py` and re-export through `config.py` for old imports/shared orchestration:

- `_get_announce_speech_hook_loaded_enabled`
- `_set_announce_speech_hook_loaded_enabled`
- `_get_speech_hook_loaded_message`
- `_set_speech_hook_loaded_message`
- public `get_*` wrappers for plugin imports.

Also export public getters through `_speech_core/settings/__init__.py` if `classicSpeech.py` imports them from the package root.

## Runtime behavior

Speak the message only after the speech hook actually transitions to registered.

Recommended plugin flow:

```python
def _register_speech_hook(self):
    if self._speechHookRegistered:
        return
    speech.extensions.filter_speechSequence.register(self._filterSpeechSequence)
    self._speechHookRegistered = True
    self._debug_log("registered filter_speechSequence hook")
    self._announce_speech_hook_loaded()
```

The announcement helper should:

- check the enable flag;
- get and strip the message;
- call `ui.message(message)` only if non-empty;
- catch/log exceptions without blocking hook registration.

This prevents repeat announcements when settings apply while the hook is already registered, but still announces on startup or when a disabled hook is re-enabled.

## Harness coverage to add

In the NVDA-master-aware harness, cover:

1. config spec has both new keys;
2. helper getters/setters update `config.conf.profiles[0]["classicSpeech"]`;
3. startup with hook enabled + announcement enabled appends exactly one `ui.message`;
4. startup with hook disabled does not announce until `_set_speech_hook_enabled(True)`;
5. calling `_set_speech_hook_enabled(True)` again while already registered does not announce again.

Keep live NVDA testing separate; static/harness confidence proves config/import/runtime hook logic, not actual installed-NVDA audio.
