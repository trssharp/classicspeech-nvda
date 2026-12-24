# Custom-label native test application

This deliberately imperfect **standalone Windows WinForms fixture** provides real unnamed native controls for manual custom-label trials and later nearby-text/OCR experiments. It does not load ClassicSpeech, modify NVDA, save user labels, implement OCR, or implement smart labeling.

## Commands

Run from the repository root, with Python 3. Use the existing NVDA development environment if desired; no packages or downloads are needed. The runner uses the installed .NET Framework 4 compiler, not a dotnet restore.

```bash
# Pure manifest/source contracts (also run on non-Windows)
python tests/classic_speech_custom_labels_fixture_harness.py

# Build only
python scripts/custom_labels_test_app/fixture.py build

# Hidden native-accessibility smoke plus pure contracts
python tests/classic_speech_custom_labels_fixture_harness.py --native
# Equivalent standalone native smoke:
python scripts/custom_labels_test_app/fixture.py smoke

# Explicit opt-in visible app; NOT part of automated smoke
python scripts/custom_labels_test_app/fixture.py interactive
```

On this workstation the verified Python is:
`<NVDA source checkout>/.venv/Scripts/python.exe`.

The build command internally is equivalent to:

```text
C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe /nologo /target:exe /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:Accessibility.dll /out:<scratch>/Fixture.exe scripts/custom_labels_test_app/Fixture.cs
```

The default executable and `msaa-evidence.json` are in:
`classic-speech-custom-labels-fixture/` under the Hermes scratch directory when run from Hermes.
The build and interactive commands also accept `--output <path>`; use an explicit scratch location, not an installed application or NVDA folder. The current default scratch path is intentionally explicit for this workstation (it does not trust TEMP/TMPDIR). Another workstation should change `SCRATCH` in the standalone runner or use `build --output`; the compiler path is also the Windows standard framework path.

Direct executable launch with `--alternate` changes title, window position, container layout, and child enumeration order. IDs, context, and keyboard tab order remain stable. Executable `--hidden --ready <file> --command <file>` is the smoke's private protocol: ready contains only the root HWND, not accessibility names or states. Command contents `named`, `toggle`, and `exit` update only this fixture. The Python runner writes each command to a same-directory temporary file, closes it, then publishes with `os.replace`; a single cleanup attempt removes any unpublished temporary file. This avoids exposing partially written commands, not a general command queue or crash-durability guarantee.

The assembly declares product/title `ClassicSpeech Custom Labels Test Fixture` and company `ClassicSpeech Project`. `Fixture.exe --metadata` reads actual compiled executable version resources using `FileVersionInfo`; the native smoke asserts those values and includes them in its evidence. The separate production bridge harness consumes that product identity, rather than inventing an application identity.

## Screen-reader-friendly manual case order

The window title and instructions are named. Tab through these controls; unnamed targets intentionally have no accessible name, including no inferred neighboring label. The manifest `scripts/custom_labels_test_app/cases.json` records intended meanings separately from actual native names; it contains no stored user-label values.

1. Container A, ID 100: blank push button ID 101, intended **Start task**, text clue above.
2. Container A: unnamed checkbox ID 102, intended **Enable alerts**, text clue beside. Space toggles its native checked state.
3. Container B, ID 200: blank push button ID 101, intended **Stop task**, clue below. This deliberately reuses ID 101 in a different container.
4. Container B: blank push button ID 103, equally spaced left/right text clues. Ambiguous future matching must not be assumed successful.
5. Container B: blank push button ID 104, painted-only **Archive** clue above. The clue is drawn on the panel, not represented by an accessible text control. This is a future OCR case only.
6. Container B: **Already named action**, ID 105. Use it to verify that a saved custom name overrides the native name when enabled, and Remove restores the native name.
7. **Expose native action name**, ID 401: changes A/101's native name to `Native Start task`, with an MSAA NameChange notification.
8. **Toggle alerts state**, ID 402: changes A/102's checked state without changing its identity.
9. **Close fixture**, ID 403: closes the app. Alt+F4 also works.
10. Optional unsupported cases after Close: container 300 has two buttons with duplicate ID 999 and one with missing ID 0. These are intentional rejection cases, not candidates for first-match persistence.

The ordinary captions for cases 1–3 are also the expected **Suggest name**
results. Cases 4–5 should leave **Custom name** empty. Cancel discards the
suggestion; choose Save only after reviewing or editing it. The fixture itself
still does not infer labels.

Containers A and B are native GroupBox/Panel controls with ordinary static-text siblings. They have stable native IDs and provider context; they are not artificially turned into dialogs to fit a particular production selector.

## What the smoke proves

The runner compiles, starts two fresh **hidden/non-activated** fixtures, and starts a separate probe process for each read. The probe enumerates native HWNDs through `EnumChildWindows` and obtains each actual MSAA provider through `AccessibleObjectFromWindow(OBJID_CLIENT)` / `IAccessible`. It reads `accName`, `accRole`, `accState`, and `accDefaultAction`, alongside `GetDlgCtrlID` and native parent IDs. It does **not** accept names or states reported through fixture control-field IPC.

It checks six manifest cases per launch: four push buttons and one checkbox with empty native names, plus a correctly named push button; push-button role 43, checkbox role 44; native default actions; enabled state; unchecked-to-CHECKED (0x10) transition; empty-to-native-name transition; repeated control ID scoped to separate containers; and duplicate/missing rejection. It compares identity/name/role snapshots across a fresh process with the layout/title/location/order variant. Its selector helper is a fixture-only oracle, not a copy of or an integration test for production labeling code.

It asserts the root window stays hidden and the foreground HWND is unchanged at checkpoints. It sends no keyboard, mouse, focus, or default-action input. Each owned process is stopped in `finally`, bounded waits are used, and native root destruction is checked. A user changing focus during the short run can cause a conservative foreground-check failure. Raw before/after external-provider snapshots are saved beside the scratch executable. Hidden controls may carry INVISIBLE/OFFSCREEN state and do not establish visible rendering or screen-reader navigation behavior.

This is **MSAA-only evidence**, not a UIA verification. UIA Name, visible-app provider differences, actual NVDA speech and keyboard focus navigation still need separate integration/manual tests. No NVDA restart, Scratchpad deployment, add-on installation, or NVDA configuration changes occur here. On non-Windows the pure tests still run and `--native` explicitly skips its Windows smoke.

## Connected production persistence replay

The additional `tests/classic_speech_custom_labels_native_harness.py` connects real observations to production capture, Library and NameOverlay. It is **provider-backed runtime replay, not a running NVDA test**. It loads the reference checkout's real `baseObject.AutoPropertyType` with the same minimal OS-independent import stubs as the focused harness, then composes the real overlay. Provider object doubles carry externally observed accName/role/state and native HWND/ID/class, not fabricated provider responses. The probe's OBJID_CLIENT / CHILDID_SELF call provenance supplies the explicit event identity. Actual production `NativeQueries` queries these still-live owned HWNDs for native classes, direct parents and siblings. No claim is made that original NVDA/MSAA relation APIs were invoked.

The C# separate-process probe now additionally records actual window class, parent HWND and parent class. Root native data, executable product metadata, title, position and all observed descendant rows are preserved in a unique `native-connection-*` scratch directory beside the built executable and isolated `labels/library.json`. Raw evidence contains transient fields; the personal library is asserted not to contain them.

Run from the repository root (Git Bash on this workstation):

```bash
export CLASSICSPEECH_NVDA_MASTER='C:/path/to/nvda-source'
export TEMP='C:/path/to/test-scratch'
export TMP="$TEMP"
PY="$CLASSICSPEECH_NVDA_MASTER/.venv/Scripts/python.exe"
# Pure injected native-query contracts; native launch test explicitly skipped:
env -u PYTHONPATH "$PY" tests/classic_speech_custom_labels_native_harness.py
# Same contracts plus real hidden provider-backed restart test:
env -u PYTHONPATH "$PY" tests/classic_speech_custom_labels_native_harness.py --native
# Existing independent fixture smoke, unchanged behavior:
env -u PYTHONPATH "$PY" tests/classic_speech_custom_labels_fixture_harness.py --native
# UIA/focused/runtime regressions:
env -u PYTHONPATH "$PY" tests/classic_speech_custom_labels_harness.py
env -u PYTHONPATH "$PY" tests/classic_speech_runtime_imports_harness.py
env -u PYTHONPATH "$PY" tests/classic_speech_latency_harness.py
```

The native connection starts two hidden/non-activated processes with different PID/HWND/title/position/child order. Production capture accepts both ID101 buttons in groups100/200 with distinct selectors, checkbox102, and named button105. Custom names persist in a real isolated Library and resolve after a fresh Library/Runtime is opened on the second launch. Production capture, not `fixture.supported`, rejects both duplicate999 buttons and missing0. The provider's new native name on101 is restored when disabled or unloaded, and Remove restores the native name on105. CHECKED is read externally and preserved alongside the custom name. Wrong app/container selectors do not match. No focus, mouse or keyboard input is sent; cleanup is bounded and windows are checked destroyed.

The restart test requests labels through the real `request_editor` and saves through `EditSession.commit`, with wx dialog display and speech delivery replaced by test stand-ins. It verifies that duplicate/missing IDs trigger the unsupported-identity message, queue no dialog, and leave the library byte-for-byte unchanged. It checks the native prefill and saves an override for the named control. This tests the command's editor boundary, not live Input Gestures, wx keyboard interaction, or audible NVDA output.

Pure injected contracts additionally cover missing intermediate IDs, duplicate container IDs, wrong process, event origin, membership, cycles, sibling/depth limits, errors, observed context mutation, schema validation and no native-query work in the name getter. These are synthetic contracts and are not described as external-provider evidence.

The initial RED was real production rejection `[None, None, None]` against actual group/panel controls, preserved in scratch `native-connection-red.log` and `native-connection-teekxy0b/provider-evidence.json`. The fixture was not changed to fake a DIALOG parent. Production now uses selector v2's generic bounded native path (see `CUSTOM_LABELS.md`), while UIA's reviewed raw adapter remains unchanged. Twin top-level windows with identical class/path remain indistinguishable, and provider churn cannot be made atomic. Unreleased v1 MSAA labels need recreation; records are preserved, not silently migrated.

## Smart Labels native checks

With the same environment as above, run:

```bash
env -u PYTHONPATH "$PY" tests/classic_speech_custom_label_suggestions_harness.py
env -u PYTHONPATH "$PY" tests/classic_speech_custom_labels_native_harness.py --native
env -u PYTHONPATH "$PY" tests/classic_speech_custom_labels_wx_editor_harness.py --native
```

- **MSAA:** In both hidden launches, A/106 is a provider-role probe, not a keyboard stop or a native split-button widget. Its external `OBJID_CLIENT` role is 62 (`ROLE_SYSTEM_SPLITBUTTON`). Before the reader allowlist fix it offered no result; afterward it suggests **More tasks**, with just the HWND visibility check bypassed in the geometry replay. The hidden target still abstains without that bypass. The separate fixture manifest keeps its existing six cases. The WinForms provider returns `E_INVALIDARG` for the fixed MSAA labeled-by direction; no positive MSAA relation is qualified.
- **UIA:** `UiaFixture.cs` runs in a separate, non-activated WPF window parked outside the screen; the check asserts the foreground window is unchanged. The custom WPF peer returns an empty target `Name` and exposes a real `LabeledBy` to the same-parent text **Explicit task label**. The live UIA client verifies the actual COM relation, roles, process, and provider visibility. Production capture and the suggestion request return the label without a geometry match or suggestion sibling scan, and do not write the library. The test supplies NVDA object descriptors and the handler/cache wiring in memory; the elements, tree walker and property calls are real Windows UIA. This qualifies one WPF case, not arbitrary providers or a deployed NVDA UIA session.
- **wx:** The real quick editor and reference NVDA `guiHelper` run with real wx controls on a private desktop that is never activated. The test checks child order and selected inserted text, dispatches wx button events to **Suggest name**, the registered **Save** default, and stock **Cancel**, and verifies modal return codes and a reopened isolated library. Provider/speech and the main-frame popup hooks are mocked. No physical Tab/Enter/Escape, real-user focus, braille, or audible NVDA output is established.
