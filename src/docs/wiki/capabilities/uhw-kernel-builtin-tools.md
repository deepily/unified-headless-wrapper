---
capability: uhw-kernel-builtin-tools
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.Tool@adb3e17678
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead@315da12b74
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.ToolListError@d74b25a0f4
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.validate_tool_list@4474e4e7fb
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.list_expected_tools@512c32cf29
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.is_known_to_gate@2cacd98e86
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_canonical_name@85057997a5
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name@b524049dfc
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry@1da168a5ca
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call@ff05c11f78
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes@51c013add9
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_unknown@15611258fe
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.note_unknown@1fa0395aac
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_unknown_tool_record@9c142464fb
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_names_in_reply@4226ed4391
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply@0838242f5b
---
# Kernel built-in tool lists and the gate's shapes

This capability knows which built-in tools an engine offers. It checks a persona's tool list before launch and turns a built-in call into the shapes the gate's rules read. It also compares the tools a model says it has with those it was granted. The launch and the permission gate call it.

## Tool lists
- `TOOLS` is the one table. Each tool is a `Tool` row: standing, neutral name, argument keys and, for engine-only tools, an `instead` entry from `build_instead`. Sets such as `GRANTABLE` and `CORE` are derived from the rows.
- `validate_tool_list` checks a role's list before it is written into a persona definition. It returns a copy when every name is current, grantable and unique. It raises `ToolListError` for an unknown engine, or with every fault found.
- `list_expected_tools` returns the tools a persona should report: every granted tool plus each ungranted arrival whose companion is granted.
- `get_canonical_name` maps a retired alias to its current name. `get_neutral_name` gives a known tool's neutral name, or `other`. `find_instead_entry` returns a refused tool's entry, or None.

## The gate
- `is_known_to_gate` says whether the gate has a shape for a tool name on an engine.
- `build_gate_shapes` turns one call into the shapes the rules read. It denies an unknown tool or an unknown `manage_task` action, with a reason. A task call gives a task shape. Other tools give one shape named for the neutral name.
- `map_tool_call` maps an engine call to its neutral tool name and keys. The adapter's function of the same name calls it.
- `find_unknown` reports what the gate does not know in a call, or None. `note_unknown` records the pair on a vetted-versions entry and returns True only the first time. The caller writes the file. `build_unknown_tool_record` builds the `gate.unknown_tool` payload.

## Vetting a launch
- `find_names_in_reply` returns the tool names a reply puts in backticks.
- `compare_vetting_reply` compares them with the granted list. The verdict is refuse when the reply names no tool or a granted core tool is missing, and admit otherwise. It lists the tools not delivered and the unexpected ones.
