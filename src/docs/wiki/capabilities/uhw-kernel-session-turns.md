---
capability: uhw-kernel-session-turns
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver@c9d6ead4d5
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn@be55bce604
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.pump_standard_output@2eb1f34ede
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.pump_standard_error@035fd85d99
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.flush_stderr_window@513f55445d
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_frame@2808d91732
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_event@a8ef2781d6
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_opening_frame@bd164da8da
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_result@8e9f79aa19
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.finalize_reply@7bb67a60f8
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.voice_out@0c4e7b0f5f
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.report_model@14c949775b
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.assess_pressure@534d9c095c
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_compaction@19d0dea3b1
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_turn@7947cbf5ba
---
# A session's messages, frames and replies

These methods of `uhw_kernel.session.Session` deliver messages, read the engine's streams, post replies and watch context and stalls. The types are on [[uhw-kernel-session]].

- `Session.deliver` drops a duplicate, writes a turn when idle, queues when busy and interrupts for an urgent message.
- `Session.write_next_turn` writes the queued messages to the engine as one turn, then acknowledges each broadcast.
- `Session.pump_standard_output` reads one frame to a line. A line too long or not JSON is dropped.
- `Session.pump_standard_error` reads stderr into `engine.stderr` records, up to a limit per minute.
- `Session.flush_stderr_window` writes `log.truncated` for the lines a window dropped.
- `Session.handle_frame` logs a frame and acts on its events.
- `Session.handle_event` moves the state and records for one engine event.
- `Session.handle_opening_frame` checks permissions and the resumed conversation at `init`, reporting a mismatch.
- `Session.handle_result` posts the reply, returns to idle and starts any queued turn. A broadcast-only turn's reply posts quietly.
- `Session.finalize_reply` finalizes a reply pyramid under the voice output settings.
- `Session.voice_out` records `voice.result`, posts to Lupin once and records `voice.posted`.
- `Session.report_model` records the model name the session's engine reports.
- `Session.assess_pressure` measures context pressure and tells the manager at the respin line. An unknown reading carries its reason.
- `Session.handle_compaction` records a compaction, re-arms the thresholds and asks for a memento.
- `Session.watch_turn` watches a busy turn for a held call or a quiet stall, under the action in force.
