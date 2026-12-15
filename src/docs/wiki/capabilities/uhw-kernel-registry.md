---
capability: uhw-kernel-registry
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.registry.RegistryError@81b017c492
  - unified-headless-wrapper-builder:uhw_kernel.registry.AdmissionRefusal@ae1cf7f1c5
  - unified-headless-wrapper-builder:uhw_kernel.registry.PersonaRow@c44bd1c9f5
  - unified-headless-wrapper-builder:uhw_kernel.registry.build_sender_id@022a6b7b69
  - unified-headless-wrapper-builder:uhw_kernel.registry.digest_fields@793fa61e54
  - unified-headless-wrapper-builder:uhw_kernel.registry.find_schema_pin_fault@ca6a1ef690
  - unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one@14e915de03
  - unified-headless-wrapper-builder:uhw_kernel.registry.classify_refusal@08344bc117
  - unified-headless-wrapper-builder:uhw_kernel.registry.Registry@4bd4d477f1
---
# The persona registry

`uhw_kernel.registry` keeps one row for each persona in a versioned JSON file, and admits spawns under the registry's lock. See [[uhw-kernel-admission]].

- `RegistryError` is raised for a registry file the kernel cannot use.
- `AdmissionRefusal` carries a refused spawn's message and `detail`. It is retryable for a quota or sign-in check.
- `PersonaRow` is the stored record of one persona.
- `build_sender_id` returns `<engine word>@<project>.deepily.ai#<persona id>`.
- `digest_fields` returns a 16-character digest of the stored field names.
- `find_schema_pin_fault` returns a sentence when the schema number lacks a matching pin or an older pinned number lacks a migration.
- `migrate_from_one` adds `due_since` and `due_told_at` to each row of a schema 1 file.
- `classify_refusal` turns an admission refusal into a message and a `detail` with its `check`.
- `Registry` loads the file, keeping a copy of an older one before migrating it, and writes it through a temporary file and a rename. A failed flush in `update_row` or `admit_spawn` undoes the change in memory.
