---
capability: uhw-kernel-turn-end
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedItem@a50b06a255
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedVerdict@a172777b1a
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedVerdict.owed@920b926873
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.evaluate_owed@7fcb28080f
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.Hold@55d7814764
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.declare_hold@d9c364d9b2
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.is_hold_live@2b53170856
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.does_hold_cover@8c7159b153
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.TurnEndState@4b80364f6e
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.Decision@2f14e48dbf
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end@9db4848ce1
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.is_stalled@840a59052d
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.is_hibernation_allowed@f03f746f10
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.render_poke_block@b23afed6ae
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_report_block@3ceee27ee1
---
# The turn-end policy: owed work, holds and pokes

`uhw_kernel.turn_end` is the pure rule for a turn's end and an idle persona. It reads no file. The control API's hold routes and the turn-end pass call it; see [[uhw-kernel-turn-end-hold-card]].

- `OwedItem` is one thing owed at turn end.
- `OwedVerdict` holds the owed items. An `unknown` verdict is not nothing owed.
- `OwedVerdict.owed` is True when an item is held.
- `evaluate_owed` builds the verdict from the four signals. The verify-after seconds are a required argument.
- `Hold` is a turn-end hold and its expiry. Its `covers` is a set of kind and id pairs, or `COVERS_ALL`, the operator's hold.
- `declare_hold` creates a hold, capped at the maximum seconds the caller gives, a required argument.
- `is_hold_live` says whether a hold has not expired.
- `does_hold_cover` says whether a hold covers an item. A hold that covers all covers every item but tickets and verification, which are never covered.
- `TurnEndState` is the state the rule reads. Its poke switch and poke cap are required.
- `Decision` is the outcome, the uncovered items and the log data.
- `decide_turn_end` picks the next action.
- `is_stalled` marks a run of pokes with no progress. The run length is a required argument.
- `is_hibernation_allowed` allows hibernation only when nothing uncovered is owed.
- `render_poke_block` writes the poke block.
- `render_idle_report_block` writes the manager's block for a stalled or idle report.
