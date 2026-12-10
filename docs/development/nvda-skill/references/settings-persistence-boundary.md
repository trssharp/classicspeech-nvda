# NVDA settings persistence boundary

Use this when an NVDA add-on setting appears to be lost after restart or after `NVDA+Control+C`.

## Required model

NVDA can expose a layered `config.conf` view and a base configuration profile (`config.conf.profiles[0]`). If an add-on intentionally writes settings to the base profile, every runtime reader must use the same base-aware config helper. Do not mix:

- panel/save code writing `config.conf.profiles[0][section]`, with
- runtime code reading `config.conf[section]` directly.

The two views can disagree while profile overlays are active. This can look like a failed save even when the key is present in `nvda.ini`.

## Regression test boundary

For each persisted setting surface, prove all of these with production methods and control doubles where full wx/NVDA is unavailable:

1. Change each persisted option and execute the owning dialog's actual Apply/OK save path.
2. Assert the exact base config values and runtime behavior.
3. Make a subsequent live change, invoke Cancel and Close, and assert restoration to the last successful baseline.
4. Invoke the same `gui.mainFrame.onSaveConfigurationCommand` route used by `NVDA+Control+C`; verify it calls the real configuration-save function while preserving the confirmation path.
5. Reconstruct a fresh config-manager/add-on state from the saved configuration and reopen the relevant panel. Assert every control and its runtime reader use the saved value.
6. Include an explicit layered-vs-base disagreement test for any base-only setting, so direct `config.conf[section]` reads cannot regress.

## Scope audit

A generic dialog transaction test is necessary but insufficient. Maintain an inventory covering every settings dialog, panel, and persisted option. For every row, require option-level Apply/OK persistence, Cancel/Close rollback, native configuration-save-route coverage, and fresh-state reopen/readback. Static source assertions and same-memory reconstruction do not satisfy the save/reload boundary.

## Concrete ClassicSpeech example

The Hotkeys panel saves `hotkeyDialogAccessKeyOnly` through base-aware helpers. The speech formatter must read the same helper, then format `Alt+F` in a dialog as `F` when enabled. A test that sets layered config false and base config true catches reader/writer split-brain behavior.
