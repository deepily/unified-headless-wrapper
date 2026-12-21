---
capability: uhw-kernel-registry
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.registry.RegistryError@81b017c492
  - unified-headless-wrapper-builder:uhw_kernel.registry.AdmissionRefusal@ae1cf7f1c5
  - unified-headless-wrapper-builder:uhw_kernel.registry.PersonaRow@50a11fd3c7
  - unified-headless-wrapper-builder:uhw_kernel.registry.build_sender_id@022a6b7b69
  - unified-headless-wrapper-builder:uhw_kernel.registry.digest_fields@793fa61e54
  - unified-headless-wrapper-builder:uhw_kernel.registry.find_schema_pin_fault@ca6a1ef690
  - unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one@14e915de03
  - unified-headless-wrapper-builder:uhw_kernel.registry.classify_refusal@08344bc117
  - unified-headless-wrapper-builder:uhw_kernel.registry.Registry@92280f90eb
  - unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_two@407a1b415c
  - unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_three@afd14f6724
  - unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_four@cd844aa793
  - unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_five@53f42aa193
---
# The persona registry

`uhw_kernel.registry` keeps one row for each persona in a versioned JSON file, and admits spawns under the registry's lock. See [[uhw-kernel-admission]].

- `RegistryError` is raised for a registry file the kernel cannot use.
- `AdmissionRefusal` carries a refused spawn's message and `detail`. It is retryable for a quota or sign-in check.
- `PersonaRow` is the stored record of one persona. Schema 5 adds the idle card's debt, the three blocked fields and `boxed`; schema 6 adds `trial`, which marks a vetting trial's row. Its states add `quota_blocked` and `login_held`.
- `build_sender_id` returns `<engine word>@<project>.deepily.ai#<persona id>`.
- `digest_fields` returns a 16-character digest of the stored field names.
- `find_schema_pin_fault` returns a sentence when the schema number lacks a matching pin or an older pinned number lacks a migration.
- `migrate_from_one` adds `due_since` and `due_told_at` to each row of a schema 1 file.
- `migrate_from_two` sets `idle_card_due` to False on each row, so no card is owed for a conversation that ended before the upgrade.
- `migrate_from_three` adds `blocked_pool`, `blocked_until` and `blocked_since`, None, to each row that lacks them.
- `migrate_from_four` sets `boxed` to False on each row, since no engine launched before the upgrade is boxed.
- `classify_refusal` turns an admission refusal into a message and a `detail` with its `check`.
- `migrate_from_five` sets `trial` to False on each row, since no row written before the upgrade is a vetting trial's.
- `Registry` loads the file, keeping a copy of an older one before migrating it, and writes it through a temporary file and a rename. A failed flush in `update_row` or `admit_spawn` undoes the change in memory.
- `add_trial_row` makes the row of one vetting trial. It is not a persona: `list_rows` and `count_census` leave it out unless asked.
