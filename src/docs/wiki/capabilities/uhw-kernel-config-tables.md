---
capability: uhw-kernel-config-tables
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.ConfigurationError@04c909b537
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.ContextWindow@635288350a
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.EngineMemory@df83760288
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.MemorySettings@294b22e63e
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.ContextPressure@3c6ddf5e24
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.normalize_model_name@c665648658
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.build_context_key@0f4bbbd1a2
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.build_memory_key@7edefac8e3
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_whole_number@8f372039e7
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_windows@2f3329a589
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_context_window@143e19f617
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory@0b64b6d057
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_engine_memory@5d3be67e78
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_required_value@cc84448c38
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_fraction@335b0883ab
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.check_word@2b06d812d0
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.parse_fraction@5ecead40fa
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_memory_settings@700f21d28b
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.load_context_pressure@3e07605c33
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.build_context_lines@d22eb474ec
  - unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.build_memory_lines@cda731c6d5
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

