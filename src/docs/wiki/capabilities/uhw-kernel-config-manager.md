---
capability: uhw-kernel-config-manager
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.singleton@1206695711
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.MissingConfigKeyError@f0a6466fda
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager@d9197d6ab2
  - unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.get_project_root@929929eb4a
  - unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.print_banner@c199384de0
  - unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.sanity_check_file_path@caf49cb2d1
  - unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.get_name_value_pairs@ec721344d7
  - unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.register_stand_in@3cfcbb436a
---
# Kernel configuration manager and stand-ins

`uhw_kernel.config.configuration_manager` is the kernel's copy of Lupin's ConfigurationManager, so the kernel reads its `kernel …` keys without importing Lupin. `utility_stand_in` supplies the few `cosa.utils.util` helpers that copy needs. Every other config module reads settings through the manager.

## The manager
- `singleton` is a decorator that keeps one instance of a class. `ConfigurationManager` uses it, so every caller shares one loaded configuration.
- `ConfigurationManager` loads a config file by block id, with inheritance and override between blocks. It answers `get` (with optional type conversion), `exists`, `get_keys` and `set_config`, and `splain_me` explains a key from the splainer file. `in_config` is the deprecated spelling of `exists`.
- `get_required` is for a setting the caller cannot proceed without. An absent or blank key raises `MissingConfigKeyError`, whose message names the key, the block id and the config path.
- `print_sections`, `print_configuration` and `print_configuration_to_stdout` show the loaded values to a person. `init` loads or reloads the configuration.

## The stand-ins
- `get_project_root` returns the project root from `LUPIN_ROOT`, or a default path when it is unset.
- `sanity_check_file_path` checks a file path before the manager opens it, and `get_name_value_pairs` turns the text of a block into name and value pairs.
- `print_banner` prints a banner line to the console.
- `register_stand_in` registers the stand-in module as `cosa.utils.util` in `sys.modules`, so the copied manager finds the helpers it expects.
