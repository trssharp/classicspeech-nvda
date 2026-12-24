# ClassicSpeech virtual-buffer structural-line research

## User intent

Do not interpret a request to make structural Browse Mode announcements less intrusive as a request to suppress them. The intended classic screen-reader presentation may instead be:

1. preserve the structural event;
2. render its user-facing text as a separate, navigable Browse Mode line;
3. retain normal structural speech/navigation semantics.

Use exact wording such as **insert structural announcements as separate virtual-buffer lines**. Do not expose a working toggle until the implementation exists; a staged dialog may show it disabled with a clear unavailable explanation.

## Proven NVDA architecture

Firefox and Chromium/Edge on the IA2 path converge on the native `gecko_ia2` virtual-buffer backend:

- Firefox: `virtualBuffers.gecko_ia2.Gecko_ia2`.
- Chromium IA2: `NVDAObjects.IAccessible.chromium.ChromeVBuf`, a `GeckoVBuf` subclass.
- Chromium UIA is separate (`NVDAObjects.UIA.chromium`) and must not be assumed to use the virtual-buffer implementation.

The IA2 backend constructs native buffer nodes in `nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp`. It calls native storage methods such as `VBufStorage_buffer_t::addTextFieldNode` and `insertNode` while recursively building the buffer.

Python/add-on-visible bindings intentionally expose reads, searches, line offsets, and selection APIs, but no supported insert/replace/mutation API for an already-created virtual buffer. An add-on must not attempt private post-build mutation.

## Consequence for delivery design

A real navigable synthetic structural line requires an NVDA-core design, not a ClassicSpeech speech-filter or runtime wrapper. It must define:

- how synthetic nodes are associated with a real boundary;
- cursor movement through the synthetic line;
- browser selection and focus mapping that skips/anchors synthetic content safely;
- exclusion from copied real page text unless explicitly desired;
- stable offsets and update/rebuild behavior;
- Python-owned localized wording and document-formatting policy.

Do not hard-code strings such as `out of list` in the C++ Gecko backend. The final speech wording is generated later by Python from structural fields, localized role strings, and verbosity/configuration policy. A core solution needs a presentation-node protocol or equivalent bridge rather than literal backend strings.

## Screen layout boundary

`virtualBuffers.useScreenLayout` changes native line-range calculation, not page semantics or buffer text. With layout on, line boundaries generally follow block controls/newlines; with it off, they may stop at field-node boundaries. A bullet appearing alone versus with its item is therefore a virtual-buffer line-topology effect. Do not reflow or insert lines from ClassicSpeech to normalize it.

## Staged ClassicSpeech UI

The Web / Browse Mode dialog may contain a **Virtual Buffer Cleanup** category for discoverability. Keep native reporting controls (Lists, Block quotes, Groupings, etc.) in Web Element Reporting. Place existing ClassicSpeech-specific presentation experiments, such as heading-continuity behavior, in Virtual Buffer Cleanup. For unavailable structural-line insertion, use an unchecked disabled native checkbox followed by explanatory static text; this is accessible and does not claim a non-existent feature.
