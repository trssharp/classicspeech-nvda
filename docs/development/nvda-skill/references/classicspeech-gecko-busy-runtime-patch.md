# ClassicSpeech Gecko initial Busy runtime patch

Use only after explicit approval for a scratchpad-only experimental runtime patch. It is not a replacement for an NVDA-core solution or live Firefox validation.

## Narrow design

1. Add a ClassicSpeech boolean config key with `default=False` and expose it in Advanced settings as experimental.
2. Import the private seams dynamically and fail closed if any target or signature is incompatible:
   - `NVDAObjects.IAccessible.mozilla.Document.reportFocus`
   - `speech.speech.getPropertiesSpeech`
3. Match only when all conditions hold:
   - focused object is the same Mozilla `Document` root;
   - its tree interceptor is `virtualBuffers.gecko_ia2.Gecko_ia2`;
   - Browse Mode (`passThrough is False`);
   - `isLoading is True`, `isReady is False`;
   - `controlTypes.State.BUSY` is present.
4. The `reportFocus` wrapper delegates unchanged for every non-match. For a match, set a `ContextVar` token and clear/reset it in `finally`.
5. The formatter wrapper consumes that token once. It makes a fresh `set(states)`, discards `BUSY`, passes the copied states onward, and leaves `obj.states` plus `_speakObjectPropertiesCache` untouched.
6. Store original methods and wrapper identities. On restore, assign the original only if the current method is exactly this wrapper. A reload may replace a still-owned prior ClassicSpeech wrapper, but must not overwrite a wrapper installed later by another add-on.
7. Install at global-plugin startup only when explicitly enabled; restore in `terminate()`. Live config changes should install/restore immediately.

## Isolated harness requirements

Stub only the target modules/classes. Test:

- disabled: no patch;
- every strict predicate non-match: native result;
- match: Busy omitted only from presentation;
- one-shot: a second formatter call remains native;
- original state object and cache are unchanged by identity/value;
- incompatible formatter signature: no partial patch;
- identity-safe unload and replacement/reload behavior.

Run the isolated harness, `py_compile` changed modules, the core harness, whitespace check, and relevant NVDA-aware harnesses. A harness that assumes the NVDA checkout is on `master` should report a branch mismatch as a verification blocker, not change the checkout to make the test pass.
