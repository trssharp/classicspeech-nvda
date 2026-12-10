# ClassicSpeech Edge notification configuration: Task 1 pattern

## Scope

Use this pattern when a ClassicSpeech feature needs a fixed external-event registry with durable base-only settings, before its UI or runtime handler exists.

## TDD boundary

Create a dedicated harness before the module. Its RED state should be a missing-import/module failure. Cover:

- complete canonical registry count, stable order, uniqueness, and excluded IDs;
- schema registration under `classicSpeech` base-only config;
- effective defaults for missing or malformed persisted enabled-ID data;
- an intentionally empty enabled list remaining empty;
- unknown, duplicate, and non-string IDs discarded while valid IDs return in registry order;
- trimmed custom messages, blank/non-string/unknown messages discarded;
- custom messages remaining stored when the associated ID is disabled; and
- deep snapshot/restore for dialog Apply/Cancel work to be added later.

## Implementation shape

- Keep the registry in one config module; derive supported-ID lookup and effective defaults from it.
- Schema uses `string_list` for enabled IDs and a `__many__` string mapping for custom messages.
- Getters fail closed: malformed enabled data resolves to defaults; malformed custom-message data resolves to `{}`.
- Setters persist only normalized, canonical data. A custom-message setter must never change enabled state.
- If config section creation is lazy, tests must invoke a public getter/setter before directly reading the backing test fixture.

## Task-only commit gate

Stage named files explicitly. Before committing, run `git diff --cached --check` and inspect `git diff --cached --name-only`; leave unrelated tracked or untracked working-tree files unstaged.
