---
capability: uhw-kernel-builtin-tools
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.ToolListError@d74b25a0f4
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.validate_tool_list@4474e4e7fb
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.list_expected_tools@512c32cf29
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.is_known_to_gate@dc65983ed4
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_canonical_name@61fb6cd3e7
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes@621d3739cc
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_unknown@15611258fe
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.note_unknown@1fa0395aac
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_unknown_tool_record@9c142464fb
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_names_in_reply@4226ed4391
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply@0838242f5b
---
# Kernel built-in tool lists and the gate's shapes

This capability knows which built-in tools an engine offers. It checks a persona's tool list before launch and turns a built-in call into the shapes the gate's rules read. It also compares the tools a model says it has with those it was granted. The launch and the permission gate call it.

## Tool lists
- `validate_tool_list` checks a role's list before it is written into a persona definition. It returns a copy when every name is current, grantable and unique. It raises `ToolListError` for an unknown engine, or with every fault found: retired aliases, retired no-ops, ungranted tools, duplicates and unknown names.
- `list_expected_tools` returns the tools a persona should report: every granted tool plus each ungranted arrival whose companion is granted. `manage_task` is included only when `run_command` is granted.
- `get_canonical_name` maps a retired alias to its current name and returns any other name unchanged.

## The gate
- `is_known_to_gate` says whether the gate has a shape for a tool name on an engine.
- `build_gate_shapes` turns one call into the shapes the rules read. It returns a deny with a reason for an unknown tool or an unknown `manage_task` action. A task call gives a task shape with its action and task id; other tools give one built-in shape.
- `find_unknown` reports what the gate does not know in a call, or None.
- `note_unknown` records the pair on a vetted-versions entry and returns True only the first time, so the record and notice are written once. The caller writes the file. `build_unknown_tool_record` builds the `gate.unknown_tool` payload for the kernel log.

## Vetting a launch
- `find_names_in_reply` returns the tool names a reply puts in backticks.
- `compare_vetting_reply` compares them with the granted list. The verdict is refuse when the reply names no tool or a granted core tool is missing, and admit otherwise. It lists the tools not delivered and the unexpected ones.
