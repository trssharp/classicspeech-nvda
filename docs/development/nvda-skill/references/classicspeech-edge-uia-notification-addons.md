# Edge UIA notification add-ons versus Browse Mode lifecycle

## Use this reference when

A user reports that an Edge/Chromium add-on removes “loading,” refresh, or tab/window chatter and asks whether it can provide a cross-browser page-load or virtual-buffer lifecycle hook.

## Evidence pattern: MSEdgeDiscardAnnouncements

The installed `MSEdgeDiscardAnnouncements` 0.10.3 add-on demonstrates a narrow **Edge UIA notification** approach:

- It is an `appModules.msedge.AppModule`, not a global Browse Mode/virtual-buffer extension.
- Its `event_UIA_notification(self, obj, nextHandler, activityId=None, **kwargs)` obtains configured activity IDs and returns without `nextHandler()` when the Edge UIA `activityId` is disabled.
- Its options include `PageLoading`, `RefreshingPage`, tab/window actions, downloads, and other Edge notifications.
- It does not inspect the current virtual-buffer identity, `isLoading`, `isReady`, document generation, or `documentLoadComplete`.

## Design boundary

Do not infer from an Edge `PageLoading` UIA activity ID that NVDA has a portable page-load-start event, nor use it as an indication that a Browse Mode virtual buffer is ready. Firefox Gecko/IA2, Chromium IAccessible2, and Chromium UIA are distinct paths.

Treat this type of add-on as evidence for a **browser-specific, notification-level** experiment only. It cannot safely be merged into a cross-browser Page Ready feature.

## Safe investigation sequence

1. Inspect the installed add-on source and its manifest before describing its behavior; store its app-module scope, event name, and filtering predicate.
2. Separate Edge UIA notifications from native Browse Mode document/root/state speech and from virtual-buffer readiness.
3. Do not copy a `return`-without-`nextHandler()` suppression pattern into a ClassicSpeech global-plugin handler. It is scope-safe only when the exact app-module event, activity ID, and user-facing notification contract have been proven.
4. Keep cross-browser Ready output tied to the existing current-focused-buffer readiness guard. Keep Loading/Busy work as a separate browser-specific diagnostic/research branch.
5. Version-check an installed add-on’s `lastTestedNVDAVersion`; installed behavior is useful evidence but not proof of compatibility with the active NVDA release.
