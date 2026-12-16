---
capability: uhw-kernel-session-state
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.session.Session@330fb3db2b
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.__init__@5457e908af
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.reset_launch_state@31b15778ea
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.record@d7ffea7067
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.set_state@230652c307
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.get_now@752c39070e
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.get_clock_words@3b955a48cf
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.write_row@83f2f6d870
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.advise@784c4fad21
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.build_kernel_message@dfcd53f31f
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.requeue_crash_block@e48539d937
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.describe_open_call@36379d6f96
  - unified-headless-wrapper-builder:uhw_kernel.session.Session.has_open_call@1bdc4980f1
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
