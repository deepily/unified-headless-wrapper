---
capability: uhw-kernel-session-state
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.Session@0e63e8d940
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__@d2f22b5adf
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.reset_launch_state@965ccf5241
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.record@799ce3d86d
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.set_state@046c94ca24
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.get_now@d4bd148094
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words@1424fa34ce
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.write_row@3d7d9cce2a
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.advise@e7dc01593e
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.build_kernel_message@2e8a8d9046
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block@e9bdbf47e3
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.describe_open_call@7eb0a7c0db
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.has_open_call@7ed6622253
---
# A session's state, records and advice

These methods of `uhw_kernel.session.Session` hold its state and write its records, row and advice. The types are on [[uhw-kernel-session]].

- `Session` is one persona's engine process.
- `Session.__init__` starts an idle session with no process.
- `Session.reset_launch_state` clears everything that belongs to one launch.
- `Session.record` hands one record to the session log and awaits it.
- `Session.set_state` writes `session.state` and changes the state.
- `Session.get_now` returns the present time in the application's zone.
- `Session.get_clock_words` returns the `HH:MM:SS` of a manager's block head.
- `Session.write_row` updates the registry row.
- `Session.advise` sends advice to the manager as a block and to the human as a card.
- `Session.build_kernel_message` builds a non-urgent `kernel` message.
- `Session.requeue_crash_block` puts a crash block at the head of the inbox.
- `Session.describe_open_call` summarises the oldest open tool call, or returns None.
- `Session.has_open_call` says whether a tool call is open.
