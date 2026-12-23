# Custom Labels — Research and implementation lessons

This project-owned document consolidates the research and implementation notes previously misplaced in Hermes skills. For current supported behavior, see `CUSTOM_LABELS.md`; for native fixture commands, see `CUSTOM_LABELS_TEST_APP.md`. These notes are rationale and test guidance, not additional release guarantees.

# Custom control labeling: capture, persistence and qualification

## 1. Establish the narrow contract and extension point

Allow explicit custom names for reliably identified named and unnamed controls. Preserve the current native name as the fallback, and leave roles, states, values, navigation and actions untouched. Treat an object's name override as the intended presentation change, not permission to rewrite NVDA behavior or arbitrary speech text.

Use ClassicSpeech's existing global plugin and app-scoped JSON records rather than requiring per-application app modules. Verify `chooseNVDAObjectOverlayClasses` dispatch in the target NVDA `source/NVDAObjects/__init__.py`; NVDA dispatches to global plugins as well as app modules. Shared backend adapters are implementation helpers, not application-specific modules. Read the object's existing application association to identify its owner; do not create an app module merely to obtain app identity.

For external comparison, inspect current documentation and source for Custom Labels (https://github.com/kefaslungu/CustomLabels) and Object Enhancer (https://github.com/BabbageCom/objEnhancer). Compare criteria/replacement separation and focused versus navigator targeting. Verify dedicated transfer UI in source rather than equating per-app file sharing with managed import/export. Recheck current compatibility and licenses before using their code.

## 2. Capture identity when the labeling command is invoked

1. Select the promised target: focused control or navigator object. Capture it before opening the editor, because popup focus must not change which control receives the label.
2. Read app identity and control properties from that same object. Navigator and focus may differ; never combine control properties from one with app identity from the other.
3. Collect an allowlisted structured snapshot: owning app identity, backend, role, candidate stable control identifier, class and bounded stable container context. Only use the native name as an editor fallback, not as a selector or a reason to reject a named control.
4. Reject protected/secure contexts and provider failures safely. Keep lifetime/request guards so callbacks after unload or target disappearance cannot apply stale edits.
5. Ask for the label and persist only the minimal data needed for matching.

Use the developer shortcuts to understand available fields, not as commands the feature must invoke:

- `NVDA+F1`: `globalCommands.script_navigatorObject_devInfo` logs `api.getNavigatorObject().devInfo` and activates the viewer when logging is enabled. It concerns the navigator control.
- `NVDA+Control+F1`: `globalCommands.script_reportAppModuleInfo` reports the focused application's executable and a specialized app-module name when present. It identifies the application, not an individual control.

Read underlying properties directly; do not parse logs or the human-readable `devInfo` strings. Inspect `_get_devInfo` in base/window/UIA/IAccessible object classes to locate candidate properties. Avoid collecting the whole dump routinely: it includes values, displayed text, volatile identifiers and Python representations; the window implementation also redraws/reads display text and UIA enumerates pattern availability. These are unnecessary work and privacy exposure for a persistent selector.

## 3. Build a conservative durable selector

Combine app/backend/role with a candidate stable ID and stable dialog/container scope. UIA AutomationId and Win32 control IDs are not globally unique. Fail closed for unknown/shared-host identity without a discriminator, missing IDs, conflicting records or known ambiguous context. Do not claim that provider IDs guarantee uniqueness without qualifications.

Exclude PID, HWND, UIA RuntimeId, Chromium renderer identifiers, Python addresses and screen coordinates from durable identity. Exclude current checked/focus state, field values and document/window text from matching; interaction, movement or restart must not invalidate the label or leak personal data. Do not add positional sibling fallback silently: reordering can attach a valid-looking label to the wrong action.

Version selector semantics independently from storage schema. Use exact structured matching, not fuzzy closest-match assignment. A save-time snapshot provides candidate evidence, not proof of uniqueness or restart stability. Reconstruct fresh objects with changed transient identifiers in tests, then independently qualify actual providers across restarts and layout changes.

## 4. Apply names without stale state or speech-path work

Use a name-only overlay; never permanently assign the custom label to `obj.name`. Inspect the supported NVDA property's cache and underlying-getter semantics before implementation. Test edit/remove/disable/unload on an already-existing object and native-name appearance after labeling; constant per-label overlays can retain stale names or feed the replacement back into identity capture.

Verify the actual overlay construction order before capturing matching fields. Global-plugin `chooseNVDAObjectOverlayClasses` runs before final dynamic-class assignment and overlay initialization; a raw API role can differ from the final native/app-overlay role. Regress this with real AutoPropertyType and an overlay that changes role, rather than composing only unchanged synthetic objects. Choose an appropriate finalized capture boundary outside the name getter.

Exit early for apps without label records, before expensive provider queries. Capture bounded context at safe capture/construction boundaries; never walk parent chains, enumerate a full tree or perform disk/network I/O from a name/speech getter. Reuse cached focus ancestry where relevant. Provider/runtime failures must return native behavior.

Treat object naming and virtual-buffer content as separate support boundaries. Object overlays do not prove Browse Mode character/arrow reading, quick navigation, Elements List or Say All. Inspect Custom Labels' changelog for collision, restart and no-label-app performance failure modes, then test those boundaries rather than assuming its implementation guarantees them. Verify speech and braille refresh separately.

## 5. Persist the first connected increment before expanding transfer

Keep personal data outside runtime/add-on folders and presentation presets, under the user's ClassicSpeech configuration data. Inject a temporary root for all tests. Prefer one versioned JSON library with app-scoped records for the initial increment: a single atomic replacement is simpler than prematurely coordinating multiple per-app files.

Write a same-directory temporary file and atomically replace; publish runtime state and announce success only after persistence succeeds. Test first-save failure against the target's class/MRO/cache as well as library data and disk bytes: attaching an overlay before a failed replacement mutates runtime even if no failed label is published. Preserve corrupt/unsupported files rather than treating them as empty writable data. Test Unicode, reload, failed replacement and schema rejection. Confirm Reset/uninstall retention policy before adding deletion behavior.

Connect capture, save, lookup, reload, edit and remove through a small native accessible editor before expanding to a rich manager. Keep gestures rebindable and initially unbound unless Tim approves bindings. Respect Save/Cancel and stale-callback boundaries; use ordinary ClassicSpeech message and popup lifecycles. Harness passes are not evidence of live audible behavior.

## 6. Qualify with a controlled native application

Build a real fixture when no problematic third-party app is available; do not ask the user to invent examples before testing can begin. Keep the fixture independent of production selectors so it can expose unsupported real-world structures rather than being shaped to make current code pass.

1. Include genuinely unnamed buttons and a checkbox, a named control, normal static text siblings, different containers with reused IDs, and deliberately weak/ambiguous identities. Include native-name appearance, state changes, layout changes and fresh-process variants.
2. Query actual Windows MSAA/UIA output from outside the fixture. Assert names, roles, states and control/container identifiers; setting Text or AccessibleName inside the app is not independent provider evidence. Identify which accessibility backend was exercised.
3. Exercise save/reload and the production runtime with provider-derived snapshots and temporary storage. Report this connected replay separately from a live NVDA process consuming those providers.
4. Keep automated native smoke runs nonactivating and bounded, with cleanup of only their own processes. Provide a separate explicit visible launch for Tim's audible test. Hidden provider tests do not prove focus speech, braille or keyboard accessibility.
5. Compare fresh launches and changed transient handles; include wrong-app and wrong-container negatives, and verify that a named control uses its current native name again after disabling or removing the override. Make ordinary ID-less static siblings and common top-level dialog structures part of qualification so conservative matching does not accidentally become unusable in normal dialogs. Distinguish an absent sibling ID from a duplicate target ID; retain safe rejection for genuine provider-query errors.
6. Publish file-based fixture commands through a closed same-directory temporary file and atomic replacement. Test complete-file publication and replacement-failure cleanup while preserving the previous target; retain bounded owned-process shutdown even when publishing the exit command fails.
7. Give a compiled fixture explicit executable/product metadata and verify it through the built artifact's FileVersionInfo. Portable application matching must consume actual metadata, not an invented value supplied only by a test double.
8. Reproduce ambiguity failures through the baseline provider wrappers as well as raw error-raising doubles. UIA AutomationId and next-sibling getters can normalize COM failures to empty string or `None`; a truncated enumeration must not be mistaken for proven uniqueness. Treat the raw-provider repair as unqualified until its own regressions and independent review pass.

Do not store full installation paths as the portable application key merely because the path is easy to retrieve. Separate runtime ownership checks from persisted identity; use a stable executable/product/package discriminator as needed, and document genuine shared-host ambiguity. Treat this as a review gate, not as a claim that a particular repair has already been validated.

## 7. Keep future smart-label suggestions separate from saved identity

Design the fixture for later inference without implementing inference during the manual-label increment. Add nearby-text arrangements on each side of a control, competing candidates across groups, and painted text absent from the accessibility tree. Maintain expected suggestions separately from the control's identifying properties.

Try explicit native label relationships before spatial guessing: current NVDA exposes `obj.labeledBy` backed by UIA LabeledBy and IA2/MSAA labeled-by relationships. Next consider bounded same-container accessible text, alignment and distance; use opt-in local Windows OCR when visible text is not exposed. Inspect the target revision's `contentRecog/uwpOcr.py` and `UwpOcr` before choosing an integration seam rather than relying on an older module name.

Keep geometry in the suggestion algorithm, never in durable control identity; moved windows must not retarget a saved name. Keep the manual label, inferred candidate and candidate provenance distinct. Preserve native names and manual labels; initially require confirmation before persisting a suggestion. Abstain on ambiguous candidates, and revalidate asynchronous results against the original control/request before presenting or saving them. OCR reads text, not an icon's semantic action. Qualify locale/RTL, scaling, occlusion, wrong groups and competing labels; establish protected-context, Screen Curtain and capture-privacy policy before adding screenshot/OCR behavior.

### Optional non-visual fallbacks

A left-aligned caption above a wider field needs two more rows with matching
control dimensions, column and vertical gap. Only geometry corroborates the
pattern. Ambiguity and intervening controls veto it. Description and numbering
are separate opt-ins, not persistent name getters. Context is requested manually.

Positional records are a deliberate exception to stable child ID requirements,
not a relaxation of the overlay. Require a stable parent path and a homogeneous
native button-class group, bounded to 2–24 non-overlapping rectangles. Compare
parent size, local rectangles, sibling order and IDs. Check native client role,
state, name and the layout again before use. Never claim action equivalence.
Tests use hidden WinForms providers with HWND visibility bypassed and a relaxed
worker deadline, not audible NVDA timing evidence. No graphics or OCR.

## Suggestion implementation and evidence

[IBM's 1995 Screen Reader/2 accessibility guidance, §1.3.1](https://www.os2site.com/sw/mmedia/misc/ibmscreenreader_2.txt)
recommended placing static prompts immediately above or to the left of the
control to avoid speaking unrelated text. That is precedent for conservative
proximity, not for IBM's off-screen display model here. [JAWS Custom Labels](https://www2.freedomscientific.com/Training/Surfs-up/Custom_Labels.htm)
is separate precedent for user-owned labels, not for applying web matching or
inferring names in ClassicSpeech.

The quick editor reads only on explicit activation and only for an unnamed,
reliably identifiable desktop target with no stored label. The target roles are
listed in `CUSTOM_LABELS.md`. Editable text additionally requires a native UIA
Edit with an explicit false IsPassword, or an unprotected MSAA client with
ROLE_SYSTEM_TEXT. An input is never a caption source. A WPF fixture exercises
single-line and multiline fields with real LabeledBy, refuses a password box,
and checks explicit saves in a separate library across two app launches. NVDA
object wrappers and overlay attachment for this WPF replay are stand-ins.
Other new target types have simulated UIA and MSAA role/state coverage, not
application-by-application or audible verification.
The same captured target, selector, library state, and active dialog are checked
before and after lookup. The provider adapters use the raw UIA `LabeledBy`
property or native MSAA `accNavigate(0x1003, CHILDID_SELF)` first. These are the
same provider relations behind NVDA's `labeledBy` getters at `161905d38`, read
without converting unexpected COM failures to an absent relation. Plain native
client HWNDs are the MSAA scope; IA2 relation arrays and virtual children are
not qualified. WinForms' `E_INVALIDARG` for the fixed extension direction means
unsupported, not a successful relationship. This first pass requires exact
immediate-parent and process membership even for an explicit link. A provider
link and a shared process do not establish shared dialog ownership across nested
containers; no ancestor/provenance walk is qualified here. A returned but unsafe
relationship vetoes geometric fallback before the linked name is read.

Fallback uses current UIA base-walker links or Win32 direct HWND siblings and
current MSAA client role/state/location. It requires exact same immediate parent
and process membership, visible non-protected static text without heading or
input semantics, and short aligned non-overlapping bounds inside the container.
It checks for overlapping or intervening items and requires a clear score lead
in both directions, without trying the runner-up. The conservative pixel bounds
can miss valid prompts at some scales. A provider could expose an unrelated
caption as static text: this is why a suggestion is editable, not authoritative.
No coordinates or captions are written to the selector or emitted as diagnostic
logs. NVDA speech output follows its normal user settings.

Only one container is enumerated, at most 24 direct siblings per pass. A
candidate needs a second identical observation. An observed tree or property
change, provider error, cycle, or soft scan-budget overrun causes abstention.
The native wx callback runs on NVDA's main GUI thread. The 350 ms scan budget
limits further work after slow calls; it cannot interrupt one blocked COM call
or bound the existing editor identity recaptures. There is no worker, timer,
polling, screen/pixel access, or default-gesture change. HWND/COM state cannot
make a cross-process provider transaction atomic or detect all ABA reuse.

The focused harness exercises ranking, raw UIA property/walker doubles, and wx
handler doubles for selection, Save, Cancel, typed text, and disposal. The
hidden WinForms bridge uses actual external MSAA/Win32 calls for hidden-target
refusal and positive/negative geometry with only the HWND visibility predicate
bypassed. Its additional provider-role case qualifies MSAA `ROLE_SYSTEM_SPLITBUTTON`
for suggestions, not a native split-button widget or its click behavior.
The opt-in WPF fixture separately verifies a real UIA `LabeledBy` link with an
empty target Name and no geometry or visibility bypass. The real wx modal
verifies the registered default action and Cancel via toolkit commands. See
[test procedure and limits](CUSTOM_LABELS_TEST_APP.md#smart-labels-native-checks).
These checks neither exercise live NVDA nor qualify a positive MSAA relation.

## 8. Add sharing on the proven library

Use data-only versioned transfer with bounded input validation and exact app+canonical-selector conflict detection, including records whose IDs differ. Preview changes and keep existing labels by default; replacement is explicit. Imported identifiers must never become local paths or executable behavior.

If storage later becomes multi-file, design a generation/manifest or equivalent recoverable commit mechanism. Independent atomic file replacements do not make a multi-app import atomic. Test cancellation and partial-write failure through the actual transaction owner, not only serialization helpers.

## Overlay lifecycle notes used by this implementation



- Inspect the target NVDA checkout's `source/NVDAObjects/__init__.py` DynamicNVDAObjectType before choosing a capture boundary. Global plugin class selection sees the raw API object, not the final composed class.
- Capture overlay-dependent identity in `initOverlayClass`, not the class-selection hook or name getter. NVDA assigns the final class, then initializes newly added classes in reversed MRO order; a first-position overlay initializes after native/app overlays. App `event_NVDAObject_init` runs afterward and is a separate limitation to qualify.
- Exercise real `baseObject.AutoPropertyType` with the faithful class-assignment/reversed-MRO initialization sequence in synthetic regression tests. Include changed role getters and primitive provider/class fields; a plain fake property implementation can conceal construction bugs.
- Keep native name fallback dynamic and non-caching, and never traverse parents or touch disk in a name getter.
- Persist an edit before mutating an already-live object's class/cache. Report attachment failure after persistence as a saved record needing object reconstruction, not as an unchanged-library save failure.
- Treat executable/product metadata as a portable identity contract, not proof of uniqueness or authenticity. Reject missing/shared-host metadata and document collisions and qualification limits explicitly.
- For fail-closed UIA uniqueness, inspect baseline getter bodies before trusting empty IDs or null relations: NVDA may normalize COMError into those same values. Reproduce failures with AST-loaded actual baseline getters, then use error-preserving current COM property reads and bounded raw walker calls with an explicit source-contract guard. Verify raw target membership and parent identity; never move this traversal into a name getter.