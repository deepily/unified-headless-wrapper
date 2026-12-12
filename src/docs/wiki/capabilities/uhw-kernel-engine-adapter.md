---
capability: uhw-kernel-engine-adapter
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_launch_line@7e17932366
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_user_frame@7313853366
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_interrupt_frame@6afe59e096
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_snap_binary@5803bb4c61
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.refuse_snap_binary@6a4064f343
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.find_text_path@8dac339e9e
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.get_call_id@a05df37da0
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.parse_frame@167cd82142
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.map_tool_call@6faac39c39
  - unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_table@c49b4dbbca
  - unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.should_narrate_unknown_window@31d80a3374
---
# Jetski-family engine adapter and context windows

`uhw_kernel.engines.jetski_family` adapts the `agy` and `jetski` engines, which share one schema. `uhw_kernel.context_window_lookup` finds a persona's context window from the model its engine reports.

- `build_launch_line` returns the launch command as a list of words. It raises `ValueError` for any binary but `agy` or `jetski`.
- `build_user_frame` builds the frame that gives the engine one user message.
- `build_interrupt_frame` returns `None`, because this family has no interrupt frame. The session sends the process group `SIGINT` instead.
- `is_snap_binary` is true when the binary resolves under `/snap/`. `refuse_snap_binary` raises `RuntimeError` in that case.
- `parse_frame` turns one output line into zero or more `EngineEvent` objects. It yields `init`, `text`, `tool_start`, `tool_end`, `usage`, `compacted` and `result`.
- One `usage` event comes from each completed agent response. The cumulative `result.usage` is never emitted.
- `find_text_path` returns the key path to the display text for an event kind, or `None`. `get_call_id` returns a step update's index as text.
- `map_tool_call` calls the one table in `builtin_tools` to map an engine tool call to a common name and keys. An unknown tool becomes `other`.
- `build_table` builds the context-window lookup from rows of engine, model, window and ceiling. The default table holds eight rows.
- Lookups go through `config.configuration_tables.get_context_window`, which returns `None` before the first report or for an unknown model. See [[uhw-kernel-config-tables]].
- `should_narrate_unknown_window` is true when a model is reported but has no row.
