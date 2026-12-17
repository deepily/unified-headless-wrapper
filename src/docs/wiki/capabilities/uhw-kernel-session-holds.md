---
capability: uhw-kernel-session-holds
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_result@2593664787
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.read_engine_error@aef33d79e2
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_quota@71548ef5a6
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.hold_for_login@c969b4c9a8
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.hold@9da8796dcf
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.read_stopped_text@3d30581b2f
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.finish_held_turn@ff067c3494
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.settle_held@3f1e48d417
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.release_hold@83ea2d949b
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.admit_turn@515e3cec4d
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.wait_after_error@f049838fcd
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.is_waiting_after_error@a46941b582
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.write_queued@e85e5384e2
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.is_still_idle@04cf8b1541
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.judge_turn_end@4ade611db0
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.acknowledge_broadcasts@68732acee1
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force@ef8a497d0a
---
# A session's errors, holds and turn-end judge

These methods of `uhw_kernel.session.Session` class an engine's error, hold a persona on its allowance or sign-in, and ask the turn-end judge for a verdict. The types are on [[uhw-kernel-session]].

- `Session.judge_result` classes a result's error through the quota keeper. It counts a bare 429 and writes `engine.refused_repeat` at the second in a row. It holds the persona for an exhausted quota or a confirmed sign-in lapse.
- `Session.read_engine_error` does the same for the text of an error step or a line of standard error. Every other class waits for the result.
- `Session.hold_for_quota` blocks the persona on an exhausted allowance. A turn still running is interrupted with the cause `quota_exhausted` and not relaunched.
- `Session.hold_for_login` reads the meter once. With a good read it holds nothing. Otherwise it holds the persona with no interrupt.
- `Session.hold` keeps the stopped message and holds the launch for one cause. `Session.read_stopped_text` gives the text of the messages the turn was answering.
- `Session.finish_held_turn` waits two seconds for the engine to leave, then ends it. `Session.settle_held` puts the persona in `quota_blocked` or `login_held` with no process.
- `Session.release_hold` lifts the held state and puts the line that reopens the turn first in the queue.
- `Session.admit_turn` asks the reserve whether a turn may be written. A deferral writes `session.turn_deferred` once for each reason. A lapsed sign-in holds the persona.
- `Session.wait_after_error` writes nothing to the engine for two seconds after an error result. `Session.is_waiting_after_error` says whether that wait runs.
- `Session.write_queued` writes what is queued, launching the engine when none runs.
- `Session.is_still_idle` says whether the turn-end policy may still act: idle, empty queue, not stopping, launch not held, no error wait.
- `Session.judge_turn_end` asks the judge for one verdict and sends any poke. A fault is one line on standard error and the session goes on.
- `Session.acknowledge_broadcasts` writes each broadcast's acknowledgement after its turn is written. A failed write leaves a durable `inbox.broadcast_ack_failed`.
- `Session.get_setting_in_force` returns a persona setting as it stands now, or the default when no source is given.
