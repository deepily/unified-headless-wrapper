---
capability: uhw-kernel-gate-settlement
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card@a16c9e9bb0
  - unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate@25a9b7abb6
---
# Effects after a gate decision

`uhw_kernel.gate_settlement` makes the effects that follow a decision of [[uhw-kernel-gate]].

- The vetted-versions file (`<home>/.lupin/kernel/engines/vetted-engines.json`), its reader and its writer live in `uhw_kernel.vetting`, not here. "Once" for an unknown tool is marked through `vetting.change_entry`. It writes the file first and returns True only the first time for an engine, version, tool and action.
- `build_unknown_tool_card` builds the notice's `message`, `priority` and `type`.
- `build_settle_gate` returns the async function the gate route awaits after a decision. It can start a waiting re-spin, or write `gate.unknown_tool` and post the notice. The function it returns raises ValueError for a vetted-versions file that is not a JSON object. It raises OSError for a path that cannot be examined. Either way it writes no record and posts no card.
