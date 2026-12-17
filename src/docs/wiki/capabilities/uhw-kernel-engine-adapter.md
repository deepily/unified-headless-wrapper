---
capability: uhw-kernel-engine-adapter
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_launch_line@fb01238caf
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_user_frame@1cc687b369
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_interrupt_frame@aefc540f1f
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_snap_binary@a89276280b
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.refuse_snap_binary@c54cc149d5
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.find_text_path@56db05f799
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.get_call_id@ca4bd006f5
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.parse_frame@447fc9db86
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.map_tool_call@346d85ccad
  - unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_table@c725607efe
  - unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.should_narrate_unknown_window@ba7d252df8
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_conversation_not_found@ffd89c6785
  - unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_transcript_path@36d9e1d30a
  - unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.build_unknown_pressure@86f030c916
  - unified-headless-wrapper-builder:uhw_kernel.context_window_lookup.describe_pressure@db66a1d806
---
# Jetski-family engine adapter and context windows

`uhw_kernel.engines.jetski_family` adapts the `agy` and `jetski` engines, which share one schema. `uhw_kernel.context_window_lookup` finds a persona's context window from the model its engine reports.

- `build_launch_line` returns the launch command as a list of words. It raises `ValueError` for any binary but `agy` or `jetski`.
- `build_user_frame` builds the frame that gives the engine one user message.
- `build_interrupt_frame` returns `None`, because this family has no interrupt frame. The session sends the process group `SIGINT` instead.
- `is_snap_binary` is true when the binary resolves under `/snap/`. `refuse_snap_binary` raises `RuntimeError` in that case.
- `parse_frame` turns one output line into zero or more `EngineEvent` objects. It yields `init`, `text`, `tool_start`, `tool_end`, `error`, `usage`, `compacted` and `result`. An `error` event comes from an error step that carries text; one with no text yields nothing. A `result` event also carries the frame's `error` and `response` text as given.
- One `usage` event comes from each completed agent response. The cumulative `result.usage` is never emitted.
- `find_text_path` returns the key path to the display text for an event kind, or `None`. `get_call_id` returns a step update's index as text.
- `map_tool_call` calls the one table in `builtin_tools` to map an engine tool call to a common name and keys. An unknown tool becomes `other`.
- `is_conversation_not_found` is true when a refused launch says the engine lacks the named conversation.
- `build_transcript_path` returns where the engine stores a conversation's transcript; the file may not exist.
- `build_table` builds the context-window lookup from rows of engine, model, window and ceiling. The default table holds eight rows.
- Lookups go through `config.configuration_tables.get_context_window`, which returns `None` before the first report or for an unknown model. See [[uhw-kernel-config-tables]].
- `should_narrate_unknown_window` is true when a model is reported but has no row.
- `build_unknown_pressure` builds the reading of a context that cannot be measured, with one of three reasons. `describe_pressure` writes a reading's status, adding the reason's sentence when it is `unknown`.
