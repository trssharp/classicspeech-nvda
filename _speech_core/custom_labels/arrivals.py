"""One optional caption in native object speech. No additional utterance or cache mutation."""
from functools import wraps
from threading import Thread
from time import monotonic
from .automatic import Visit
from .arrival_provider import Rejected, collect, describe


def _reporting_navigator():
    try:
        import scriptHandler
        return getattr(scriptHandler.getCurrentScript(), "__name__", "") == "script_navigatorObject_current"
    except Exception:
        return False


class SingleFlight:
    def __init__(self):
        self.thread = None
        self.status = "idle"

    def run(self, job, budget=0.035):
        # A provider can hang past its cooperative scan budget. Abandon late
        # results and skip further requests until that same worker exits.
        if self.thread is not None and self.thread.is_alive():
            self.status = "busy"
            return None
        results = []
        def work():
            try:
                results.append(job())
            except Exception:
                pass
        deadline = monotonic() + budget
        self.thread = Thread(target=work, daemon=True, name="ClassicSpeechLabel")
        self.thread.start()
        self.thread.join(max(0, deadline - monotonic()))
        if self.thread.is_alive() or monotonic() > deadline:
            self.status = "timeout"
        elif results:
            self.status = "complete"
            return results[0]
        else:
            self.status = "provider-error"
        return None


class Arrivals:
    def __init__(self, runtime):
        self.runtime = runtime
        self.debug = None
        self.worker = SingleFlight()
        self.visit = Visit()
        self.module = self.pending = None
        self.busy = False

    def install(self, module, public=None):
        if self.module is not None:
            return
        original = module.getObjectSpeech
        @wraps(original)
        def wrapped(obj, *args, **kwargs):
            sequence = original(obj, *args, **kwargs)
            if self.module is None or self.busy or not sequence or not self.runtime.library.enabled:
                return sequence
            self.busy = True
            try:
                reason = args[0] if args else kwargs.get("reason")
                return self._present(obj, getattr(reason, "name", None), sequence)
            except Exception:
                return sequence
            finally:
                self.busy = False
                self.visit.cancel()
        self.original, self.wrapped = original, wrapped
        module.getObjectSpeech = wrapped
        self.module = module
        # NVDA's report-current command calls the re-export, not the internal
        # module global used by speakObject. Never replace a third-party alias.
        self.public = None
        if public is not module and getattr(public, "getObjectSpeech", None) is original:
            self.public = public
            public.getObjectSpeech = wrapped

    def close(self):
        module, self.module = self.module, None
        if module is not None and module.getObjectSpeech is self.wrapped:
            module.getObjectSpeech = self.original
        if module is not None and self.public is not None and self.public.getObjectSpeech is self.wrapped:
            self.public.getObjectSpeech = self.original
        self.public = None
        self.pending = self.debug = None
        self.visit.cancel()

    def navigator(self, obj, is_focus):
        self.pending = None
        options = self.runtime.library.automatic
        if not is_focus and self.runtime.library.enabled and (options.review or options.positional):
            self.pending = (obj, monotonic())

    def read(self, obj):
        try:
            description = describe(obj, review=self.source == "review")
        except Rejected as error:
            self.outcome = error.args[0]
            return None
        if not description:
            self.outcome = "unsupported-target"
            return None
        self.backend = description[0]
        options = self.runtime.library.automatic
        only_saved = not getattr(options, self.source)
        app = None
        if self.backend == "IAccessible" and (options.positional or options.numbers):
            from .model import app_identity, role_name
            if role_name(obj) == "BUTTON":
                try:
                    app = app_identity(obj)
                except Exception:
                    pass
        if only_saved and app not in self.runtime.library.position_apps:
            self.outcome = "no-positional-record"
            return None
        pair = self.worker.run(lambda: collect(description, options, app, only_saved))
        if isinstance(pair, Rejected):
            self.outcome = pair.args[0]
            return None
        self.outcome = "no-candidate" if self.worker.status == "complete" else self.worker.status
        return pair

    def _present(self, obj, reason, sequence):
        import api
        runtime = self.runtime
        options = runtime.library.automatic
        if reason not in ("FOCUS", "QUERY", None) or not (options.focus or options.review or options.positional):
            return sequence
        pending, self.pending = self.pending, None
        if reason == "QUERY" and (options.review or options.positional) and _reporting_navigator():
            source, current = "review", lambda: api.getNavigatorObject()
        elif pending and pending[0] is obj and monotonic() - pending[1] < 0.3:
            source, current = "review", lambda: api.getNavigatorObject()
        elif reason == "FOCUS":
            source, current = "focus", lambda: api.getFocusObject()
        else:
            return sequence
        if not getattr(options, source) and not (options.positional and runtime.library.position_apps):
            return sequence
        self.source = source
        started = monotonic()
        self.outcome, self.backend = "provider-error", "unknown"
        try:
            return self._lookup(obj, sequence, source, current)
        finally:
            elapsed = (monotonic() - started) * 1000
            if self.debug is not None:
                try:
                    # Only fixed classifications and duration, never provider data.
                    self.debug(f"auto-label source={source} backend={self.backend} "
                               f"result={self.outcome} elapsed_ms={elapsed:.1f}")
                except Exception:
                    pass

    def _lookup(self, obj, sequence, source, current):
        runtime = self.runtime
        if current() is not obj or obj.treeInterceptor is not None:
            self.outcome = "not-current-or-document"
            return sequence
        import speech
        say_all = getattr(getattr(speech, "sayAll", None), "SayAllHandler", None)
        if say_all and say_all.isRunning():
            self.outcome = "say-all"
            return sequence
        # getObjectPropertiesSpeech just updated this cache. Its name includes
        # manual overlays; a missing property is not evidence of an empty name.
        def state():
            props = obj._speakObjectPropertiesCache
            role = props["role"]
            role = getattr(role, "name", role)
            states = props["states"]
            protected = any(getattr(s, "name", s) in ("PROTECTED", "PASSWORD_EDIT") for s in states)
            dialog = runtime.dialog
            allow = dialog is None or (source == "focus" and getattr(dialog, "_returningFocus", False) is True)
            return dict(enabled=runtime.alive and runtime.library.enabled and allow,
                        safe=runtime.safe(), protected=protected, role=role, native=props["name"],
                        saved=None, options=runtime.library.automatic)
        initial = state()
        options = initial["options"]
        if (initial["enabled"] and initial["safe"] and not initial["protected"]
                and initial["role"] == "BUTTON" and options.descriptions and getattr(options, source)
                and not getattr(obj, "_customLabels", None)):
            from .automatic import spoken_button_description
            from .model import backend_name
            props = obj._speakObjectPropertiesCache
            if (props.get("description") and backend_name(obj) == "UIA"
                    and obj.UIAElement.cachedFrameworkID == "WPF"):
                description = props["description"]
                output = spoken_button_description(sequence, initial["native"], description, options.notify)
                if output is not None:
                    if (current() is not obj or obj.treeInterceptor is not None or state() != initial
                            or obj._speakObjectPropertiesCache.get("description") != description):
                        return sequence
                    self.backend, self.outcome = "UIA", "spoken-description"
                    return output
        ticket = self.visit.begin(obj, source, **initial)
        if ticket is None:
            if not initial["enabled"] or not initial["safe"] or initial["protected"]:
                self.outcome = "editor-open" if runtime.dialog is not None and not initial["enabled"] else "restricted"
            elif initial["native"]:
                self.outcome = "already-named"
            else:
                self.outcome = "unsupported-role"
            return sequence
        pair = self.read(obj)
        if not pair:
            return sequence
        positional = None
        if pair[0].position and initial["options"].positional:
            positional = runtime.library.lookup(pair[0].position)
        result = self.visit.consume(ticket, current(), *pair, positional_label=positional, **state())
        if not result:
            self.outcome = "snapshot-changed" if pair[0] != pair[1] else "stale-or-ineligible"
            return sequence
        if result.number:
            from .context import numbered
            output = numbered(sequence, result.number, initial["role"])
            self.outcome = "numbered" if output is not sequence else "no-role-token"
            return output
        if result.label in sequence:
            self.outcome = "already-spoken"
            return sequence
        self.outcome = "match"
        if result.notify:
            return result.complete(sequence)
        # Keep prefix commands before the name and all native commands in order.
        index = next(i for i, item in enumerate(sequence) if isinstance(item, str))
        return [*sequence[:index], result.label, *sequence[index:]]