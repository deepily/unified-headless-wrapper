---
capability: uhw-kernel-turn-end
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedItem@68ffcce718
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedVerdict@f4d199f114
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.OwedVerdict.owed@117dc112a5
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.evaluate_owed@22f46f6479
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.Hold@907f3122cb
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.declare_hold@7843840c12
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.is_hold_live@1a12bccd25
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.does_hold_cover@b72c22c479
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.TurnEndState@b1bddc6201
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.Decision@b2911b5809
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_turn_end@fb69b3479d
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.is_stalled@b2d6355947
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.is_hibernation_allowed@9e3bb19c24
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.render_poke_block@8b6d45840f
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_report_block@98bdabe841
---
# The turn-end policy: owed work, holds and pokes

`uhw_kernel.turn_end` is the pure rule run when a turn ends with an empty queue, and while the persona is idle. It reads no file; the kernel wires it to the stores and the engine.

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
