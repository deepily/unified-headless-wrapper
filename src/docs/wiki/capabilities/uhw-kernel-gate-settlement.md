---
capability: uhw-kernel-gate-settlement
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_settlement.find_vetted_engines_path@ac38a8ee89
  - unified-headless-wrapper-builder:uhw_kernel.gate_settlement.read_vetted_engines@b3ee1e2516
  - unified-headless-wrapper-builder:uhw_kernel.gate_settlement.mark_unknown_tool_seen@0296d29585
  - unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card@169ba111f3
  - unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate@3db8c0e996
---
# Effects after a gate decision

`uhw_kernel.gate_settlement` makes the effects that follow a decision of [[uhw-kernel-gate]].

- `find_vetted_engines_path` returns `<home>/.lupin/kernel/engines/vetted-engines.json`.
- `read_vetted_engines` returns that file as a dict, empty when it is absent or its path cannot be examined. It reads it with `file_reading.read_json_object`, which raises ValueError when the file is not a JSON object.
- `mark_unknown_tool_seen` returns True, after writing the file, the first time for an engine, version, tool and action.
- `build_unknown_tool_card` builds the notice's `message`, `priority` and `type`.
- `build_settle_gate` returns the async function the gate route awaits after a decision. It can start a waiting re-spin, or write `gate.unknown_tool` and post the notice.
