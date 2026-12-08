---
capability: uhw-kernel-config-admission-reread
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionSettings@9ed49c9d05
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfiguration@52a3aca214
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_settings@bad533c05c
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.load_admission_configuration@a299a94e84
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.get_file_identity@dce71cc29d
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_refusal_message@5eeee78817
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_refusal_detail@b58604406d
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_refused_census@44ca6e6eb0
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_deferred_wake_record@32075773ac
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.build_spoken_line@496275c4b0
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader@abae6f7e65
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_splainer.get_splainer_line@b3cc74cf33
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_splainer.build_refusal_text@5b86696c88
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_splainer.find_unexplained_settings@53db908153
---
# Admission settings and their reread

The admission settings are the capacity and host-reserve limits that decide one spawn. `configuration_reread` loads them, caches them and reloads them when the config file changes; `configuration_splainer` turns a bad setting into text the operator can act on. The admission code in `uhw_kernel.admission` calls `AdmissionConfigurationReader.get_current` once per admission.

## Loading
- `AdmissionSettings` is the immutable record of the six admission settings. `load_admission_settings` reads and validates them from configuration pairs.
- `AdmissionConfiguration` holds the values used to decide a single admission. `load_admission_configuration` builds and validates one.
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
