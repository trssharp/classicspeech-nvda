"""Accept an immediate reset without accepting other General-dialog previews."""
import copy

from .config_core import _ensure_classic_speech_section


def _baseline(dialog):
    # Keep native write-target objects by identity, not deep-copied profiles.
    return {key: value for key, value in dialog.__dict__.items()
            if key.startswith('_original')}


def _install(dialog, baseline):
    dialog.__dict__.update(baseline)


def _copy_path(source, target, path):
    for key in path[:-1]:
        source = source.get(key, {})
        if key not in target:
            target[key] = {}
        target = target[key]
    key = path[-1]
    if key in source:
        target[key] = copy.deepcopy(source[key])
    else:
        target.pop(key, None)


def accept_reset(dialog, reset_saved, preview_reset, paths):
    """Run a confirmed reset against accepted state, then resume other previews.

    No confirmation belongs here: a declined action must never touch snapshots.
    reset_saved runs with the accepted runtime/raw/native state installed; it
    must change only its declared domain. Controls/working registries remain
    dialog-local. preview_reset reinstalls that domain into the prior preview.
    Only paths owned by the reset are copied into the live raw configuration.
    """
    accepted = _baseline(dialog)
    dialog._captureTransactionBaseline()
    preview = _baseline(dialog)
    updated = accepted
    try:
        _install(dialog, accepted)
        dialog._restoreTransactionBaseline()
        reset_saved()
        dialog._captureTransactionBaseline()
        updated = _baseline(dialog)
        # Helpers can materialize default sections as a side effect. Accept only
        # explicitly owned raw leaves, including their original absence elsewhere.
        raw = copy.deepcopy(accepted['_originalClassicSpeech'])
        for path in paths:
            _copy_path(updated['_originalClassicSpeech'], raw, path)
        updated['_originalClassicSpeech'] = raw
        updated['_originalClassicSpeechPresent'] = bool(raw) or accepted['_originalClassicSpeechPresent']
    finally:
        _install(dialog, preview)
        try:
            dialog._restoreTransactionBaseline()
        finally:
            _install(dialog, updated)
            # Raw snapshots contain saved keys, not the unrelated live preview.
            # Resume the controls' preview even when reset/restore raises; never
            # save it or include it in the accepted reset baseline.
            dialog.keyLabelsPanel.apply_live(save=False)
    conf = _ensure_classic_speech_section()
    for path in paths:
        _copy_path(updated['_originalClassicSpeech'], conf, path)
    preview_reset()
