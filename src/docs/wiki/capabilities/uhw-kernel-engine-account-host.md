---
capability: uhw-kernel-engine-account-host
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.MeterRead@37d2c00f22
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process@13bf8ba850
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.is_usage_answer@d4c76f08e1
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.read_usage_meter@d8bc3d6dfa
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.AccountMonitor@e7bb8fdd02
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.fix_token_modes@560b872669
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting@c5947e57b8
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_meter_loop@5c7f26082e
---
# Engine account on the host

`uhw_kernel.engine_account_host` runs the `agy` usage meter, keeps the engine's token files in order and writes the account's records. [[uhw-kernel-engine-account]] holds the state. Processes, clocks and writers are passed in, so tests need no network.

- `run_process` runs a command with the file-storage variable set and no terminal. It returns the exit code and output, or `None` and empty text when the program is absent or too slow.
- `is_usage_answer` is true for the parsed JSON of a usage answer.
- `read_usage_meter` runs the meter, then the model list if the reply is a usage answer. It returns a `MeterRead`.
- `AccountMonitor` watches one account on this host. `poll` reads the meter and retries once after five seconds before declaring a lapse.
- On an answer, `poll` writes one `engine.meter` record for each bucket, and `engine.login` when the state turns `ok`.
- On a failure, `poll` marks the login `lapsed` and writes that once. It posts a sign-in card at most once for each remind interval.
- `poll` returns whether the sign-in is good.
- `build_lapse_card` builds the urgent alert naming the host, the account and the sign-in command.
- `build_status` builds the `engine_account` part of the status page.
- `run_meter_loop` polls on the meter interval and reapplies the credit setting until stopped. A failed read is printed and the loop goes on.
- `fix_token_modes` sets the token file to 600 and its folder to 700 when they are looser. It writes `engine.login.mode_fixed` for each change.
- `apply_overage_setting` writes both credit switches true for `allow` or false for `never`. It raises `ValueError` for any other value.
- It writes one `engine.overage` record for each settings file it changes.
