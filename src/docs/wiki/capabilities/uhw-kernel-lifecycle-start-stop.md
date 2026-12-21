---
capability: uhw-kernel-lifecycle-start-stop
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore@9740a80630
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.__init__@f2d0d5b932
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.push@18143ba209
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.remove@83364a3a72
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.read_inherited@8e700337f0
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.send_notification@899ffc2fdf
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_descriptor_names@89aa7ea4bb
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.plan_reattach@073b852bbf
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.find_names_to_release@2b6ae26741
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.is_engine_living@9f679ef4b1
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_failed_spawn_fields@c37163d385
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_dismissed_fields@ebb69a5231
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.settle_row_in_passage@dbf4cee958
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.discard_partial_line@ea65d325c2
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.get_stop_budget_seconds@e6200b2b32
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.check_stop_budget@9ce0601868
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.get_stop_card_wait_seconds@d47165210c
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.decide_stop_outcome@8ee6f61d48
---
# Lifecycle: descriptors, start and stop

`uhw_kernel.lifecycle` keeps personas alive across a kernel restart and decides how a stop ends. The crash and memento parts are on [[uhw-kernel-lifecycle-crash-memento]].

- `DescriptorStore` parks and recovers engine pipes with systemd's per-service descriptor store. `push` and `remove` send the requests.
- `read_inherited` returns the descriptors inherited from systemd as a name-to-descriptor map. `send_notification` sends a datagram to the `NOTIFY_SOCKET` socket.
- `build_descriptor_names` returns the three names a persona's pipes are parked under.
- `plan_reattach` decides, for each non-closed row, `reattach` or `resume_pending`. A row reattaches when it names a live process and all three descriptors came back.
- `is_engine_living` is the one test of a living engine. The reattach plan and the settling of rows in passage both use it.
- `find_names_to_release` names each inherited descriptor that no reattached row uses.
- `settle_row_in_passage` decides what a start does with a row left in a state of passage. `provisioning` closes as a failed spawn, `dismissing` as dismissed, and `respinning` goes idle with no process. A vetting trial's row, given as `trial`, is closed whatever its state and never resumed.
- `build_failed_spawn_fields` and `build_dismissed_fields` return the fields that close a row.
- `discard_partial_line` drops a pipe's text through the first newline after a reattach.
- `get_stop_budget_seconds` returns the seconds a plain stop may take. `check_stop_budget` refuses settings that let a stop outlast `TimeoutStopSec`.
- `get_stop_card_wait_seconds` returns how long the stop may wait for its cards, never past the unit's limit less the margin.
- `decide_stop_outcome` returns the persona's outcome at a plain stop and whether its row is marked stopped in a turn. The outcome is `killed`, `cut` or `drained`.
