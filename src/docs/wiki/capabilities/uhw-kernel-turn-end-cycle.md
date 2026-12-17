---
capability: uhw-kernel-turn-end-cycle
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndSettings@8f15752919
  - unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_turn_end_settings@f95735ee8b
  - unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.select_goal_line@613fb4326b
  - unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.TurnEndJudge@16b220d780
  - unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.build_signature@9f34ab65db
  - unified-headless-wrapper-builder:uhw_kernel.turn_end_cycle.write@0448f9e8b1
---
# The turn-end policy's judge

`uhw_kernel.turn_end_cycle` connects the pure policy of [[uhw-kernel-turn-end]] to the kernel, with one judge for each persona. The persona's session and the host's pass share it.

- `TurnEndSettings` holds the eleven `kernel turn end …` settings, one field for each key. `build_turn_end_settings` builds it from the kernel's settings values. It raises `KeyError` for a missing key.
- `select_goal_line` returns the goal line that ends a poke to a persona of a role, with the first eight hex digits of its SHA-256. Managers, workers and any other role each have a line. It returns an empty line and None when the goal line is off.
- `TurnEndJudge` is the policy of one persona. It reads the owed set, the row's hold and the switches. It writes the record, sends the poke and posts the idle card. It outlives a session, so a woken persona keeps its cap.
- `reset_episode` forgets the episode's pokes, at a real message or a changed store.
- `is_recheck_due` says whether the recheck seconds have passed since the last decision. The first look of a persona never judged starts the clock and returns False.
- `judge_turn_end` judges the persona once and acts. Nothing happens unless the persona is idle before and after the store is read. A held persona is not poked.
- A poke writes `turn_end.poke`, the tick's cap `turn_end.cap_reached` and pokes off `turn_end.poke_suppressed`. Every other outcome writes `turn_end.verdict`.
- A dropped poke counts for nothing and is judged again at the next look.
- `assess_progress` compares the owed set with the one the last poke named. A changed set clears `stalled`. An unchanged one counts the poke as unproductive, and enough in a row mark the row stalled.
- `tell_stalled` tells the manager, or posts one low card when there is none.
- `settle` posts the idle card a person is owed, once, when the persona settles. It clears the debt either way.
- `build_signature` returns the sorted id and status pairs of the owed rows. `write` writes one record through a writer that may or may not be awaitable.
