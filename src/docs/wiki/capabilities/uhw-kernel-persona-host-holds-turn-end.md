---
capability: uhw-kernel-persona-host-holds-turn-end
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_quota_keeper@5dd6261a29
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_quota_pass@cd99d8ca18
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.return_held_persona@157cc521a3
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.get_turn_end_judge@5325697c17
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_owed_reader@bf595ee0d4
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.run_turn_end_pass@3ca7595496
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.send_poke@2f0f3015bb
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box@d0abab0e1e
  - unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.set_topic@dc77ba4a8b
---
# Persona host: quota holds, turn end, box and topic

These `PersonaHost` methods keep the quota block and sign-in hold, run the turn-end pass and judge, build a persona's box and set its topic. See [[uhw-kernel-persona-host-launch]] for the rest of the class.

- `get_quota_keeper` returns the kernel's one quota keeper, built on first use. It returns None where no engine account is monitored.
- `read_quota_policy` reads the quota policy from the last settings that passed.
- `run_quota_pass` reopens due allowances, returns held personas whose hold is over and retries deferred turns. One persona's failure is one line on standard error.
- `return_held_persona` lifts a hold and wakes the persona on its conversation, the reopening line first.
- `write_queued_of` writes a persona's queued messages under its wake lock and records the engine launched.
- `get_turn_end_judge` returns a persona's one judge, built on first use. It returns None where the policy is not connected.
- `find_owed_reader` finds what reads a persona's owed rows. `read_owed_rows_from_lupin` reads them from Lupin's task store off the event loop.
- `run_turn_end_pass` runs the quota pass and judges every persona with no session, until stop is set. It waits the recheck seconds between passes, less when a block ends sooner. `get_pass_wait` says how long it waits. `forward_stop` ends the wait at stop.
- `judge_sessionless_personas` judges each idle row with no session once. `is_wakeable_for_poke` says whether a row may be poked.
- `send_poke` delivers a poke through `deliver`, or drops it while the wake lock is held or a live session is not idle. It returns whether it delivered.
- `get_manifest` returns a persona's rendered manifest, kept after the first load, or None.
- `build_box` builds the function that boxes a line for one launch, or None with the box switched off. The box is given the engine's two state folders, the persona's folder and the shared writable folders as read at that launch. It is also given the places the kernel renders into the worktree. It loads the trust gate's box module only when called.
- `find_main_checkout_of` returns the main checkout the persona's session was built with.
- `read_setting_in_force` and `read_rider` read a persona's setting, and its rider, as the row and manifest hold them now.
- `set_topic` sets a persona's topic from a frame, cut to 64 characters, and writes one `persona.setting` record. A closed persona is left alone.
