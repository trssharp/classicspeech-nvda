# ClassicSpeech v4: Rate Carry, Selector Transactions, and System Scripts

## When this applies

Use this note when a same-synth Voice Profile switches Voice/Variant through the queue-bound Preview-style transaction and a driver changes dependent settings (especially Rate) as a side effect.

## Proven ordering model

For automatic full-profile routes, preserve the established v18-style transaction:

1. Apply category Voice and Variant selectors.
2. Carry the *current NVDA configured Rate* into the transaction if the category has no explicit Rate override.
3. Apply explicit category overrides last.
4. Restore the original live driver state after the owned speech sequence.

This is intentionally narrower than replaying all configured public settings. A broad configured-base layer can overwrite or mask working category Pitch/Review behavior on driver-sensitive engines.

### Meaning

- Variant may choose its voice character and alter a driver's live rate.
- Native configured Rate is the shared default across categories.
- An explicit category Rate overrides that shared Rate.
- Do not replay historical category baseline Rate/Pitch/other dependent values.
- Do not globally reapply Pitch, Volume, Inflection, or all settings merely because Rate needs carrying; prove each setting separately.

## Regression coverage

The profile-routing harness must assert that a nested record with Voice/Variant but no explicit Rate produces a snapshot containing the configured Rate. Also preserve existing tests that explicit profile values override the configured base and that baseline-only dependent values do not become automatic overrides.

## System-script routing

Route native one-shot System commands by exact current script identity at the speech-filter boundary, not by globally wrapping `ui.message` and not by matching message text.

Example: NVDA `script_dateTime` (`NVDA+F12`) reports time on first press and date on second press through one `ui.message` call. Adding only `script_dateTime` to the explicit System-script allowlist gives both announcements one complete System Voice Profile transaction without affecting unrelated messages.

Add the exact identity to the System-scope regression list and retain a negative assertion that ordinary unscoped output does not acquire the System profile.

## Live verification

After deployment and plugin reload:

1. Test a same-Voice/different-Variant synth across Focus, Review, and System; shared native Rate should remain stable.
2. Test a category with an explicit Rate; it must win over native configured Rate.
3. Check pitch-sensitive synths before accepting a broader base-setting change.
4. Test `NVDA+F12` once and twice; time and long date should both use System, while unrelated focus speech remains Focus.

## Settled scope boundaries

- Automatic cross-synth switching is permanently out of scope for ClassicSpeech Voice Profiles. Helper-hosted and legacy engines make driver changes unsafe during queue-bound category speech. Profiles select only the active synth's supported Voice, Variant, and public settings.
- Do not create a separate language-profile layer merely because a synth offers language through Voice or Variant. Those selectors already express the choice; native NVDA language commands remain native.
- Do not route every `ui.message` to System. Add new System routes only for an exact script identity or narrowly owned origin, with a negative regression proving ordinary unscoped output remains native.

## Additional safeguards and RC checkpoint

- Preserve Review movement boundary ownership through command-only fragments, including language commands, until the first text-bearing Review fragment arrives.
- For NVDA Remote, send a copied speech sequence with local `ConfigProfileTriggerCommand` items removed; local NVDA must keep the original triggered sequence.
- Before declaring an RC: run the full harness gate, deploy with a timestamped scratchpad backup plus source/runtime comparison, then package a clean `.nvda-addon` excluding tests and Python cache files. Verify the archive manifest/version, packaged plugin compilation, expected layout, and SHA-256.
