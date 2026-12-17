---
capability: uhw-kernel-turn-end-hold-card
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.build_stored_hold@8310911bdf
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.read_hold@435312e5e8
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.is_person_message@37f7f5dc81
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.mark_idle_card_due@c235860688
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.IdleCardDecision@499905ffe1
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.decide_idle_card@713905716b
  - unified-headless-wrapper-builder:uhw_kernel.turn_end.render_idle_card@dd0843f32c
---
# The stored hold and the idle card

`uhw_kernel.turn_end` also holds the form a hold takes in a persona's registry row. It also holds the rule for the one quiet card a person is owed when a persona settles. The policy itself is in [[uhw-kernel-turn-end]].

- `build_stored_hold` builds the row's `hold` object from a `Hold` and who declared it, `persona` or `operator`. The object holds the reason, expiry, declarer, awaiting word and covers.
- `read_hold` reads that object back as a `Hold`, and returns None for None. It raises `KeyError` when the reason, expiry or covers is missing.
- `is_person_message` says whether a message is a person's. Only a `voice` message can be one.
- A `voice` message is a person's when sent through the operator's route, or when its frame's direction is `human_to_ai`.
- `mark_idle_card_due` says whether the card is due after a turn is written. It is when it already was, or any message of the turn is a person's.
- `IdleCardDecision` says whether a verdict posts the card, and the row's debt after it.
- `decide_idle_card` takes each verdict. An outcome other than not-owed or honored posts nothing and leaves the debt.
- A settled outcome posts the card when the debt is due and the switch is on. It clears the debt either way.
- `render_idle_card` renders the low-priority info card. Not-owed says nothing is owed. Honored counts what waits under the hold and gives its reason. Another outcome raises `ValueError`.
