---
capability: uhw-kernel-settings-digest
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.settings_digest.select_kernel_settings@8ccbafd513
  - unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text@85bbd3c7d5
  - unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest@b688828a56
  - unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_settings_text@c678de9a16
  - unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_settings_digest@5e60cf76f9
  - unified-headless-wrapper-builder:uhw_kernel.settings_digest.find_changed_names@dd13e5c433
  - unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_settings_changed_record@8cefb6ff77
  - unified-headless-wrapper-builder:uhw_kernel.settings_digest.has_changed_since_start@8403f2da6d
---
# The digest of the kernel's settings

`uhw_kernel.settings_digest` digests the settings whose name begins `kernel `. `kernel.settings_changed` is written only when the digest differs from the previous valid read.

- `select_kernel_settings` keeps the `kernel ` settings.
- `build_canonical_text` serializes a value with sorted keys and no spaces.
- `compute_canonical_digest` returns the SHA-256 of that text.
- `build_settings_text` returns the canonical text of the kernel settings.
- `compute_settings_digest` returns its SHA-256.
- `find_changed_names` lists the settings that changed between two reads.
- `build_settings_changed_record` builds the record's fields, or None when nothing changed.
- `has_changed_since_start` backs `settings_changed_since_start` in `GET /status`.
