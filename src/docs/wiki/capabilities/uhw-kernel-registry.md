---
capability: uhw-kernel-registry
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.registry.RegistryError@25926047fe
  - unified-headless-wrapper-builder:uhw_kernel.registry.AdmissionRefusal@a9734c03a5
  - unified-headless-wrapper-builder:uhw_kernel.registry.PersonaRow@904f7eff21
  - unified-headless-wrapper-builder:uhw_kernel.registry.build_sender_id@88f1d61aa2
  - unified-headless-wrapper-builder:uhw_kernel.registry.digest_fields@f5721d8819
  - unified-headless-wrapper-builder:uhw_kernel.registry.find_schema_pin_fault@2058a6d282
  - unified-headless-wrapper-builder:uhw_kernel.registry.migrate_from_one@0adce58a22
  - unified-headless-wrapper-builder:uhw_kernel.registry.classify_refusal@f39708af2c
  - unified-headless-wrapper-builder:uhw_kernel.registry.Registry@e684316ecb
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
