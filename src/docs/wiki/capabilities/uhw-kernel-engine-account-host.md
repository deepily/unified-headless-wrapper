---
capability: uhw-kernel-engine-account-host
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.MeterRead@99a30046a8
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process@875893a69f
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.make_shared_hook_file@86d0f544c7
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.is_usage_answer@18ef03c75a
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.read_usage_meter@37dc592cd3
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.AccountMonitor@89a95104f2
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.fix_token_modes@926776b94b
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.apply_overage_setting@41f8844264
  - unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_meter_loop@1d6b4111ed
---
# Engine account on the host

`uhw_kernel.engine_account_host` runs the `agy` usage meter, keeps the engine's token files in order and writes the account's records. [[uhw-kernel-engine-account]] holds the state. Processes, clocks and writers are passed in, so tests need no network.

- `run_process` runs a command with the file-storage variables set and no terminal. It returns the exit code and output, or `None` and empty text when the program is absent or too slow.
- `make_shared_hook_file` makes `~/.gemini/config/hooks.json`, holding `{}`, when nothing has that name. It writes it through `write_whole_file` with `keep_existing`, so nothing there is replaced.
- It returns None when a plain file that is not empty stands there, else the words for what is wrong. It raises nothing.
- `is_usage_answer` is true for the parsed JSON of a usage answer.
- `read_usage_meter` runs the meter, then the model list if the reply is a usage answer. It returns a `MeterRead`.
- `AccountMonitor` watches one account on this host. `poll` reads the meter and retries once after five seconds before declaring a lapse.
- On an answer, `poll` writes one `engine.meter` record for each bucket, and `engine.login` when the state turns `ok`.
- On a failure, `poll` marks the login `lapsed` and writes that once. It posts a sign-in card at most once for each remind interval.
- `poll` returns whether the sign-in is good.
- `build_lapse_card` builds the urgent alert naming the host, the account and the sign-in command. The command sets every file-storage variable.
- `build_status` builds the `engine_account` part of the status page.
- `run_meter_loop` polls on the meter interval and reapplies the credit setting until stopped. A failed read is printed and the loop goes on.
- `fix_token_modes` sets both token files to 600 and their folder to 700 when they are looser. It writes `engine.login.mode_fixed` for each change.
- `apply_overage_setting` writes both credit switches true for `allow` or false for `never`. It writes each changed file whole and raises `ValueError` for any other value.
- It writes one `engine.overage` record for each settings file it changes.
