---
capability: uhw-kernel-builtin-tools
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.Tool@26b3242670
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_instead@5c43fb1fce
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.ToolListError@4cb48f4485
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.validate_tool_list@b0c59b2cd6
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.list_expected_tools@33e63732c9
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.is_known_to_gate@835590b270
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_canonical_name@d16b9093fc
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.get_neutral_name@bfd05adada
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_instead_entry@04fb80ac92
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.map_tool_call@4004f2487c
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_gate_shapes@c7d1bbe46f
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_unknown@940073a290
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.note_unknown@83eb6c385e
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_unknown_tool_record@a1313aee85
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_names_in_reply@2d61fc8679
  - unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply@4521f258cc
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
- `compare_vetting_reply` compares them with the granted list. The verdict is refuse when the reply names no tool or a granted core tool is missing, and admit otherwise. It names the cause (`no_tool_named` or `core_tool_missing`, empty on admission), so no caller matches the reason's prose. It lists the tools not delivered, the unexpected ones and the granted tools the reply also reports.
