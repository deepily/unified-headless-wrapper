---
capability: uhw-kernel-manifest-settings
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.manifest.check_setting_blocks@f6d986d055
  - unified-headless-wrapper-builder:uhw_kernel.manifest.find_manifest_value@98f0710d98
  - unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting@2a798ba335
---
# Per-persona manifest settings

`uhw_kernel.manifest` checks and reads the `pressure`, `watch` and `memory` blocks of a manifest. The manifest itself is on [[uhw-kernel-manifest]].

- `check_setting_blocks` checks each block against its admitted keys, words and number ranges.
- `read_persona_setting` reads one dotted setting at the moment of use. The row's override wins, then the manifest's value, then the default.
- `find_manifest_value` returns the manifest's value at a dotted key, or `None`.
