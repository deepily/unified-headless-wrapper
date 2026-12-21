---
capability: uhw-kernel-config-admission-reread
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionSettings@db74936241
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfiguration@829a5210ff
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_settings@1ca70332aa
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_configuration@fd5c7f2774
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.get_file_identity@337bcf5933
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_refusal_message@d2fa77acf3
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_refusal_detail@6758a8ea02
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_refused_census@789b5de2e0
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_deferred_wake_record@ff9f806734
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_spoken_line@a9e330d811
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader@a2fa8b8b50
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_splainer.get_splainer_line@2dee02acf2
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_splainer.build_refusal_text@9140875748
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_splainer.find_unexplained_settings@a5b320f69d
---
# Admission settings and their reread

The admission settings are the capacity and host-reserve limits that decide one spawn. `configuration_reread` loads them, caches them and reloads them when the config file changes; `configuration_splainer` turns a bad setting into text the operator can act on. The admission code in `uhw_kernel.admission` calls `AdmissionConfigurationReader.get_current` once per admission.

## Loading
- `AdmissionSettings` is the immutable record of the six admission settings. `load_admission_settings` reads and validates them from configuration pairs.
- `AdmissionConfiguration` holds the values used to decide a single admission. They are the six admission settings, the memory table and its settings, the quota settings and the overage word.
- It also holds `box_enabled`, the box's switch, and `box_shared_folders`, the box's shared folders, both taken at each launch. `load_admission_configuration` builds and validates one. It reads `kernel gate box enabled` as a required setting that must be `true` or `false`, and the shared folders through `read_shared_folders`.
- `get_file_identity` returns a file's inode, size and modification time. The reader compares it to see whether the file changed.

## The reader
- `AdmissionConfigurationReader` caches the configuration and reloads it when the file identity changes. `get_current` returns the configuration for one admission.
- `take_settings_changes` returns and clears the pending `kernel.settings_changed` records. `has_changed_since_start` reports whether the last good read differs from the starting one.
- After `get_current` raises on a bad file, `announce` returns the spoken error line once.

## Refusals
- `build_refusal_message` makes the one-sentence refusal for a configuration error, and `build_refusal_detail` makes its detail dictionary.
- `build_refused_census` builds the `fleet.refused` payload for a spawn refused for a bad key. `build_deferred_wake_record` builds the `session.resume_deferred` fields for a wake met by a bad key.
- `build_spoken_line` builds the one line the human hears for a refused state of the file.
- `get_splainer_line` returns the splainer text for a key, or None when it is missing or blank. `build_refusal_text` builds the operator-facing refusal for a rejected setting, and `find_unexplained_settings` lists the keys that have no splainer line, in input order.
