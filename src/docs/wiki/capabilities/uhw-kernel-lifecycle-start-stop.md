---
capability: uhw-kernel-lifecycle-start-stop
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore@4404e475cf
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.__init__@3045d33a27
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.push@4010fdd2eb
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.remove@7492089232
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.read_inherited@9e861914f5
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.DescriptorStore.send_notification@57703bd01e
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_descriptor_names@da4bebaa88
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.plan_reattach@bda0bbd1d6
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.find_names_to_release@406607435b
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.is_engine_living@3b331343b1
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_failed_spawn_fields@a83ef71e1b
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.build_dismissed_fields@3082708a89
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.settle_row_in_passage@01a0c551d0
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.discard_partial_line@a62d98a27c
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.get_stop_budget_seconds@731fd83ae6
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.check_stop_budget@8492cc51b9
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.get_stop_card_wait_seconds@7a90f786b4
  - unified-headless-wrapper-builder:uhw_kernel.lifecycle.decide_stop_outcome@8638de6a90
---
# Lifecycle: descriptors, start and stop

`uhw_kernel.lifecycle` keeps personas alive across a kernel restart and decides how a stop ends. The crash and memento parts are on [[uhw-kernel-lifecycle-crash-memento]].

- `DescriptorStore` parks and recovers engine pipes with systemd's per-service descriptor store. `push` and `remove` send the requests.
- `read_inherited` returns the descriptors inherited from systemd as a name-to-descriptor map. `send_notification` sends a datagram to the `NOTIFY_SOCKET` socket.
- `build_descriptor_names` returns the three names a persona's pipes are parked under.
- `plan_reattach` decides, for each non-closed row, `reattach` or `resume_pending`. A row reattaches when it names a live process and all three descriptors came back.
- `is_engine_living` is the one test of a living engine. The reattach plan and the settling of rows in passage both use it.
- `find_names_to_release` names each inherited descriptor that no reattached row uses.
- `settle_row_in_passage` decides what a start does with a row left in a state of passage.
- `build_failed_spawn_fields` and `build_dismissed_fields` return the fields that close a row.
- `discard_partial_line` drops a pipe's text through the first newline after a reattach.
- `get_stop_budget_seconds` returns the seconds a plain stop may take. `check_stop_budget` refuses settings that let a stop outlast `TimeoutStopSec`.
- `get_stop_card_wait_seconds` returns how long the stop may wait for its cards, never past the unit's limit less the margin.
- `decide_stop_outcome` returns the persona's outcome at a plain stop and whether its row is marked stopped in a turn. The outcome is `killed`, `cut` or `drained`.
