---
capability: uhw-kernel-restart-guard
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.build_idle_check_command@d6bad4213e
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.build_container_reading_command@e4775b72c9
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.build_restart_command@31505c7e42
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.parse_instant@a812058281
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.parse_container_reading@3854a04432
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.parse_stamp@19651ff2a8
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.get_jobs_of_others_in_flight@548c9de861
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.is_deploy_under_way@c0e9415122
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.list_holds@44b5d18763
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.wait_until_clear@8c335b9950
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.is_readable@7f662c7158
  - unified-headless-wrapper-builder:uhw_kernel.restart_guard.judge_restart@7858fd722f
---
# The guard on restarting the test server

`uhw_kernel.restart_guard` decides, from readings its caller passes in, whether the reconnect test may restart Lupin's test server. It runs no command and reads no file.

- `build_idle_check_command` returns the command, environment and folder of Lupin's own idle check.
- `build_container_reading_command` returns the `docker inspect` argv for a container's creation and start times.
- `build_restart_command` returns the `docker restart` argv.
- `parse_instant` reads an instant with a zone and raises ValueError without one.
- `parse_container_reading` returns the two instants as ( created, started ).
- `parse_stamp` returns the deploy stamp's commit and time.
- `get_jobs_of_others_in_flight` returns 0 only for idle check exit code 0, and 1 for every other answer.
- `is_deploy_under_way` is True when a reading is missing, the stamp is later than the start, or the container started less than the settling time ago.
- `list_holds` returns the sentences saying why the test may not restart now; an empty list means it may.
- `wait_until_clear` asks again at each step until no hold is left or the wait limit would be passed.
- `is_readable` is True when a `Reading` holds its creation time, start time and stamp.
- `judge_restart` says afterwards whether the one restart seen was the test's own, and names the reason when it was not.
