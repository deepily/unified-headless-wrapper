---
capability: uhw-kernel-turn-end
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedItem@a50b06a255
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedVerdict@a172777b1a
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedVerdict.owed@920b926873
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.evaluate_owed@7289af165d
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.Hold@55d7814764
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.declare_hold@c96c77a3da
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.is_hold_live@2b53170856
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.does_hold_cover@d416f3dc89
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.TurnEndState@e1f8d0758e
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.Decision@2f14e48dbf
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end@9db4848ce1
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.is_stalled@4fb53340d5
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.is_hibernation_allowed@f03f746f10
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.render_poke_block@b23afed6ae
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_report_block@3ceee27ee1
---
# The turn-end policy: owed work, holds and pokes

`uhw_kernel.turn_end` is the pure rule for a turn's end and an idle persona. It reads no file. No kernel module calls it yet; the wiring comes in a later build phase.

- `OwedItem` is one thing owed at turn end.
- `OwedVerdict` holds the owed items. An `unknown` verdict is not nothing owed.
- `OwedVerdict.owed` is True when an item is held.
- `evaluate_owed` builds the verdict from the four signals.
- `Hold` is a turn-end hold and its expiry.
- `declare_hold` creates a hold, capped in length.
- `is_hold_live` says whether a hold has not expired.
- `does_hold_cover` says whether a hold covers an item; tickets and verification are never covered.
- `TurnEndState` is the state the rule reads.
- `Decision` is the outcome, the uncovered items and the log data.
- `decide_turn_end` picks the next action.
- `is_stalled` marks three pokes with no progress.
- `is_hibernation_allowed` allows hibernation only when nothing uncovered is owed.
- `render_poke_block` writes the poke block.
- `render_idle_report_block` writes the manager's block for a stalled or idle report.
