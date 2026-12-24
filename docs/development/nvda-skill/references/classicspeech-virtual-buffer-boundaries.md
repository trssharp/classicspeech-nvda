# ClassicSpeech virtual-buffer boundary research

## Product boundary
The historic `spec.docx` Web Processor roadmap has four phases:
1. Page Summary — implemented as count-only, ready-buffer-gated reporting.
2. Optional loading / buffer-ready messages — add-on-owned and lower risk.
3. Browse cleanup — repeated structural exit presentation; avoid broad text filtering.
4. Virtual-buffer transformation — experimental and high risk.

Do not describe phases 3–4 as browser-agnostic: Browse Mode backends differ (Gecko versus Chromium and others), even though NVDA provides common APIs.

## Source-backed structural information
NVDA virtual buffers expose structural nodes and ranges internally:
- `VirtualBuffer._iterNodesByType("list" | "table" | "landmark" | "container")` yields `VirtualBufferQuickNavItem` with `textInfo` start/end ranges.
- `BrowseModeTreeInterceptor.getEnclosingContainerRange()` finds the current container using the `"container"` / `"landmark"` node types.
- Native commands already move to the start/end of an enclosing container by collapsing the corresponding `TextInfo` range (`script_moveToStartOfContainer`, `script_movePastEndOfContainer`).
- `TextInfo.getTextWithFields()` exposes field commands such as `controlStart`, `controlEnd`, and `formatChange` plus control-field metadata.
- Gecko maps list/list-item/table node types from IA2 roles; other backends supply their own searchable attributes.

These are private/internal APIs, not a stable add-on insertion API.

## Add-on versus native virtual-buffer boundaries

Before implementing a Browse Mode request, establish whether the desired outcome is a **speech projection** or a **real virtual-buffer change**:

- Add-ons may privately inspect ready `VirtualBuffer` / `TextInfo` data, field stacks, stable identities, and `getTextWithFields()` output.
- NVDA's Python-facing helper bindings expose buffer creation, queries, text/range lookup, line offsets, and selection offsets, but no supported content/node insertion or replacement API.
- A temporary modification to a returned text-with-fields stream can affect a speech presentation path; it does **not** create a real arrow-navigable buffer line, change native offsets, affect copy/selection, or survive a refresh.
- Firefox and Chromium IA2 converge at the Gecko-style virtual-buffer backend. Chromium UIA is a separate non-`VirtualBuffer` path and must be treated separately.
- Native C++ buffer node construction is compiled into NVDA's helper/backend factory. A normal add-on DLL cannot register a replacement backend. An out-of-process helper can transform or produce speech, but cannot mutate NVDA's in-process virtual buffer.

If a requirement needs synthetic navigable lines, offset-aware selection/copy behavior, or backend construction changes, record it as an NVDA-core architectural feature. Do not merge an add-on experiment merely because its configuration UI and static harnesses pass; require live Browse Mode proof for any speech-path claim.

## Screen layout is not speech formatting

`virtualBuffers.useScreenLayout` changes the line range selected from the already-built buffer; it does not change the buffer's semantic fields or add/remove text. `VirtualBufferTextInfo._getLineOffsets` passes `maxLineLength` and `useScreenLayout` to the native helper. With screen layout on, the helper breaks lines at block controls or line feeds; with it off, it may break at any field node. Therefore a bullet exposed in a child/adjacent field can be read alone with screen layout off but alongside its item with it on. This is a line-range/accessibility-tree-topology effect, not a ClassicSpeech token-order issue.

Do not try to normalize bullet placement by inserting, deleting, or merging virtual-buffer lines. Keep Screen Layout in the native Browse Mode settings and preserve the helper's line-offset behavior.

## Safe experiment sequence
For reducing noisy nested exits, do **not** insert synthetic physical lines in the virtual buffer first. It would alter offsets and can affect Browse cursor, Say All, Quick Navigation, copied text, selection, Braille, and backend-specific buffer semantics.

Instead:
1. Choose exactly one pattern, initially repeated `out of list`.
2. Detect a qualifying virtual-buffer boundary transition and count only unambiguous nested list exits.
3. Authorize a narrowly scoped replacement of the immediate matching native structural-exit burst, e.g. `Out of 15 nested lists`.
4. If boundary lookup, count, timing, or the expected native sequence is ambiguous, preserve native speech unchanged.
5. Keep it opt-in/default-native and test Firefox plus Edge, cursor movement, Say All, Braille, selection/copy, and plugin reload.

Boundary detection decides **whether and what** to compact. Replacing native speech still requires a scoped speech interception path; generating fresh speech alone would duplicate the native burst.
