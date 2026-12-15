---
capability: uhw-kernel-config-tables
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.ConfigurationError@e0ddbce2dd
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.ContextWindow@0f41bacedc
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.EngineMemory@85abd055b4
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.MemorySettings@8c7b5969a1
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.ContextPressure@0a46bbb91e
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.normalize_model_name@063a7da962
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.build_context_key@08abbbd9b6
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.build_memory_key@04bc646c7f
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_whole_number@7e68e3dc0f
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows@577dc0647a
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_context_window@dbe6d64065
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory@8f021e47c4
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_engine_memory@571a2bb054
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_required_value@b536ec87ec
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction@08e0087df9
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word@142ab53c24
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction@7271977bd4
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory_settings@c3ba9b7238
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_pressure@b28aafb43a
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.build_context_lines@929419df1c
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.build_memory_lines@aa5048d2b1
---
# Context and memory tables

These modules read the kernel's tables of per-model and per-engine limits, and the quota rules, from configuration pairs. Each loader validates what it reads and raises `ConfigurationError` for a key it cannot read. The turn-end policy, memory monitor and engine account code consume the frozen records they return.

## Tables
- `ConfigurationError` is raised when a key under one of the two prefixes cannot be read. It carries the key and the reason.
- `ContextWindow` holds the token limits of a model's context window, and `EngineMemory` the memory limits of an engine. `MemorySettings` holds the memory thresholds and respin window, and `ContextPressure` the six context pressure thresholds. All four are immutable.
- `normalize_model_name` turns each run of colons, equals signs or spaces into one hyphen. `build_context_key` and `build_memory_key` build the configuration key for a model or engine. `parse_whole_number` and `get_required_value` read one value or raise.
- `load_context_windows`, `load_memory`, `load_memory_settings` and `load_context_pressure` build the tables and records from pairs. `get_context_window` looks up the row for an engine and model, and returns `None` for a model of `None`. `get_engine_memory` returns the row for an engine.
- `check_fraction` checks that a text is a number above 0 and at most 1 when closed, or below 1 when open. `check_word` checks that a text is one of the allowed words. Each raises `ConfigurationError` naming the setting; the callers keep their own bound and error words.
- `parse_fraction` reads a required key and checks it with `check_fraction`. A missing key raises `ConfigurationError`.
- `build_context_lines` and `build_memory_lines` build aligned lines for a person to read.

