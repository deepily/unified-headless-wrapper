---
capability: uhw-kernel-memory-kill-watch
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.read_oom_kill_count@1fb9a20a13
  - unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.get_seeded_kill_count@ab6f02e4f0
  - unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.KillCount@70154f242e
  - unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.KillCount.__init__@6a0f2e5359
  - unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.KillCount.find_new_kills@0e9725af2d
  - unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.watch_kill_count@c3bb4d7191
  - unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.find_kills_at_engine_end@cc922e321d
  - unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.open_kill_counter@88aae232e7
  - unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.wait_for_counter_change@96b8a237ba
  - unified-headless-wrapper-builder:uhw_kernel.memory_kill_watch.read_counter@dae983568a
---
# Memory kill watch

`uhw_kernel.memory_kill_watch` finds engine processes killed by the memory controller. It reads the `oom_kill` count in a scope's `memory.events` file.

- `read_oom_kill_count` returns the count from the file's text, or 0 when the line is absent.
- `get_seeded_kill_count` gives an engine taken back at the kernel's start the file's reading, so an old kill is not told again.
- `KillCount` keeps the kills already told for one launch. `find_new_kills` returns the kills beyond those and records them as told.
- `open_kill_counter` opens the file read-only. `wait_for_counter_change` waits for a priority event, with a timeout. `read_counter` reads the count from the start.
- `watch_kill_count` reports each new kill until the file disappears or the watch is stopped.
- `find_kills_at_engine_end` reads the file once more when the engine ends.
