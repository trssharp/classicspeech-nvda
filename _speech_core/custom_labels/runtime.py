"""Dynamic name-only overlay; no file I/O or identity traversal in the getter."""
from __future__ import annotations
from .model import app_identity, capture as capture_identity, safe_context, protected


from baseObject import AutoPropertyType


class NameOverlay(metaclass=AutoPropertyType):
    # NVDA AutoPropertyType generates a non-caching name descriptor. Calling the
    # next getter directly avoids both recursion and native property-cache reuse.
    _cache_name = False

    def initOverlayClass(self):
        # NVDAObjects.DynamicNVDAObjectType initializes reversed final MRO.
        # As the first overlay we run after native/app overlay initializers,
        # so role, class and provider fields all describe the final object.
        runtime = self._customLabelRuntime
        self._customLabels = (runtime, runtime.capture(self))

    def _get_name(self):
        runtime, selector = getattr(self, "_customLabels", (None, None))
        if runtime is not None and selector is not None and runtime.alive and runtime.library.enabled and runtime.safe():
            try:
                label = runtime.library.lookup(selector)
                if label and not protected(self):
                    return label
            except Exception:
                pass
        return super()._get_name()


class Runtime:
    def __init__(self, library, *, capture=capture_identity, safe=safe_context, can_write=lambda: True):
        self.library = library
        self.can_write = can_write
        self._capture = capture
        self._capturing = False
        self.safe = safe
        self.alive = True
        self.generation = 0
        self.dialog = None
        self.arrivals = None

    def capture(self, obj):
        if self._capturing:
            return None
        self._capturing = True
        try:
            return self._capture(obj)
        finally:
            self._capturing = False

    def attach_existing(self, obj, selector):
        """Apply the same instance-only overlay composition NVDA uses at creation.

        Needed for the first label in an app: its already-existing target took
        the no-label-app fast path before the library had any records.
        """
        obj._customLabels = (self, selector)
        if not isinstance(obj, NameOverlay):
            obj.__class__ = type("CustomLabel_" + type(obj).__name__, (NameOverlay, type(obj)), {})
        obj.invalidateCache()

    def choose(self, obj, classes):
        if self._capturing or not self.alive or not self.library.apps:
            return
        try:
            if app_identity(obj, allow_local=True) not in self.library.apps:
                return
            # Only the app fast-path runs on the raw API object. Capture in
            # initOverlayClass after NVDA has assigned and initialized overlays.
            obj._customLabelRuntime = self
            classes.insert(0, NameOverlay)
        except Exception:
            return

    def close(self):
        self.alive = False
        if self.arrivals is not None:
            self.arrivals.close()
        self.generation += 1
        dialog, self.dialog = self.dialog, None
        if dialog is not None:
            dialog.EndModal(0)


def create_runtime():
    from ..nvda_settings_backup import data_folder, _may_write_files
    from .store import Library
    import os
    root = data_folder()
    # Resolve config path only; Library never creates it during load.
    if not root:
        raise ValueError("NVDA configuration folder unavailable")
    runtime = Runtime(Library(os.path.join(root, "Labels")), can_write=_may_write_files)
    from .arrivals import Arrivals
    runtime.arrivals = Arrivals(runtime)
    import speech
    speech_module = getattr(speech, "speech", speech)
    if callable(getattr(speech_module, "getObjectSpeech", None)):
        runtime.arrivals.install(speech_module, speech)
    return runtime