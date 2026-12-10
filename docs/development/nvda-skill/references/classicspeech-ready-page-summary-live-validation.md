# ClassicSpeech: readiness-gated Page Summary and live browser validation

Use this note when adding or changing opt-in automatic Browse Mode summaries.

## Safe runtime contract

- Keep automatic reporting default-off and fail closed for malformed persisted ConfigObj values.
- Let NVDA run its native `event_documentLoadComplete` handling first (`nextHandler()`), then defer only the summary work.
- Require the **current focused** tree interceptor to be the event document, Browse Mode capability (`_iterNodesByType`), and `isReady is True`.
- Recheck setting, focused-document identity, capability, and readiness in the deferred callback. Drop stale work silently.
- Keep one pending callback globally, owned solely by the current focused document. Cancel and clear it immediately on focus leaving that document; never maintain a background-tab queue.
- Use `VirtualBuffer.VBufHandle` replacement plus `isLoading` as the reload-generation boundary: duplicate events for the same ready handle dedupe, while a refreshed buffer on the same Python tree-interceptor can report again.
- Bound retries by readiness, not a blind report delay. Stop/clear delayed callbacks on replacement and `terminate()`.
- Reuse the existing manual-summary formatter/counting path. Do not move QuickNav, focus, caret, selection, review cursor, or add a speech filter/browser DOM branch.

## UI and transaction rules

- Preserve native wx controls and checkbox state announcements.
- Page Summary choices must be transactional: initial snapshot, live Apply state, Apply baseline refresh, Cancel, and window close each cover every option independently.
- If a metadata option such as Title is represented in the element list, keep it visually first but store/configure it separately from actual Quick Navigation item types.

## Required harness coverage

Test disabled setting, raw persisted bool/string normalization, ready report once, loading retry, same-document reload, repeated-event dedupe, setting disabled after scheduling, focus change to another/non-Browse document, within-document focus preservation, stale callback cancellation, retry exhaustion, title fallback exceptions, no QuickNav/focus/filter mutation, and termination cleanup.

## Live log interpretation

Test Firefox and Edge independently. Firefox/Gecko may naturally emit several native sequences such as `document, busy`, initial control focus, and title/document busy before the deferred count summary; Edge can be quieter. Do not attribute native busy speech to ClassicSpeech without log evidence.

Native NVDA commonly already announces the document title during page load. Before adding a second summary title or designing a Title toggle to affect native speech, verify the exact NVDA source path and whether there is a narrow supported setting/hook. Do not suppress native page-load speech with a broad ClassicSpeech speech filter.

## Scratchpad validation

Before restarting installed NVDA: back up the whole scratchpad plugin payload, copy only approved runtime files, compare source/deployment hashes, and compile the deployed Python using native Windows paths. Then restart installed NVDA only with explicit authorization and run the Firefox/Edge matrix.
