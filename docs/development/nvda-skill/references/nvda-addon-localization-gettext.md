# NVDA add-on localization and gettext boundary

Use when adding translation/localization support to an NVDA add-on.

## Activation is code, not a manifest flag

NVDA's add-on developer guide states that each add-on Python module containing translatable strings must initialize the add-on gettext domain:

```python
import addonHandler
addonHandler.initTranslation()
```

Wrap user-visible strings with `_()`, `pgettext()`, `ngettext()`, or `npgettext()` and add a preceding `# Translators:` comment describing context.

There is no general manifest Boolean that enables translation.

## Package layout

Ship compiled messages at:

```text
locale/<language>/LC_MESSAGES/nvda.mo
```

Keep editable translator sources such as `nvda.po` in the project and provide a generated POT template/workflow.

A locale-specific manifest may live at:

```text
locale/<language>/manifest.ini
```

Only `summary` and `description` are translated there; other ordinary manifest fields are ignored.

## Scratchpad limitation

`addonHandler.initTranslation()` cannot be called from code that is not running as an installed add-on, including NVDA Scratchpad modules. For projects routinely tested from Scratchpad:

1. Keep translation initialization behind a narrow add-on-context boundary.
2. Installed add-on execution should use the add-on gettext domain.
3. Scratchpad and outside-NVDA harness execution must fail safely to English without accidentally using NVDA core's catalog.
4. Add startup/import tests for both installed-add-on-shaped and Scratchpad-shaped execution before bulk-wrapping strings.

## Implementation sequence

1. Inventory every user-visible string in runtime, settings UI, scripts, messages, and manifest metadata.
2. Introduce the tested translation initialization boundary.
3. Wrap strings and add translator comments in focused batches.
4. Generate/update the POT catalog deterministically.
5. Add one test locale and compile its `nvda.mo`.
6. Verify package membership for POT/PO policy, compiled MO files, and locale manifests.
7. Test the installed package under that NVDA language; static source checks alone do not prove catalog loading.

## Pitfalls

- Do not treat `addonHandler.initTranslation()` as a manifest option.
- Do not call it blindly from Scratchpad code.
- Do not translate only dialog titles while leaving labels, confirmations, status messages, and script descriptions as raw literals.
- Do not ship only `.po`; runtime gettext loads the compiled `.mo`.
- Do not let locale-specific manifests redefine fields beyond the supported translated subset.
