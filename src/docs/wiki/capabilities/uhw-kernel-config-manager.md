---
capability: uhw-kernel-config-manager
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.singleton@825fe2438f
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.MissingConfigKeyError@dde0491d35
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.ConfigurationManager@7db78106ec
  - unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.get_project_root@132cbdd68e
  - unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.print_banner@3fcdc669a5
  - unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.sanity_check_file_path@a9bbd1d434
  - unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.get_name_value_pairs@95d0e94f80
  - unified-headless-wrapper-builder:uhw_kernel.config.utility_stand_in.register_stand_in@7cd8c03a84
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
