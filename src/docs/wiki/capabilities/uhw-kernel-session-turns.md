---
capability: uhw-kernel-session-turns
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.deliver@eadc2aaad7
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.write_next_turn@fcb1421efd
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.pump_standard_output@948a0dfce9
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.pump_standard_error@ec316b0eba
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.flush_stderr_window@47e1ace6dc
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_frame@99c77f087c
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_event@9d8da718a6
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_opening_frame@7a1f81912e
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_result@79c9f76f82
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.finalize_reply@d2d372c2a3
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.voice_out@141df7a995
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.report_model@3ade18cb9f
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.assess_pressure@e82d3fb716
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_compaction@25b4a75b5d
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.watch_turn@51b83ec8b3
---
# A session's messages, frames and replies

These methods of `uhw_kernel.session.Session` deliver messages, read the engine's streams, post replies and watch context and stalls. The types are on [[uhw-kernel-session]].

- `Session.deliver` drops a duplicate, writes a turn when idle, queues when busy and interrupts for an urgent message.
- `Session.write_next_turn` writes the queued messages to the engine as one turn.
- `Session.pump_standard_output` reads one frame to a line. A line too long or not JSON is dropped.
- `Session.pump_standard_error` reads stderr into `engine.stderr` records, up to a limit per minute.
- `Session.flush_stderr_window` writes `log.truncated` for the lines a window dropped.
- `Session.handle_frame` logs a frame and acts on its events.
- `Session.handle_event` moves the state and records for one engine event.
- `Session.handle_opening_frame` checks permissions and the resumed conversation at `init`.
- `Session.handle_result` posts the reply, returns to idle and starts any queued turn.
- `Session.finalize_reply` finalizes a reply pyramid under the voice output settings.
- `Session.voice_out` records `voice.result`, posts to Lupin once and records `voice.posted`.
- `Session.report_model` records the model name the session's engine reports.
- `Session.assess_pressure` measures context pressure and tells the manager at the respin line.
- `Session.handle_compaction` records a compaction, re-arms the thresholds and asks for a memento.
- `Session.watch_turn` watches a busy turn for a held call or a quiet stall.
