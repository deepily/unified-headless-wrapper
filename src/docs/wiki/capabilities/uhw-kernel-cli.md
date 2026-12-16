---
capability: uhw-kernel-cli
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.cli.UsageError@6bd7b8f3a1
  - unified-headless-wrapper-builder:uhw_kernel.cli.Unreachable@7e5a7ef95a
  - unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line@8c9f1f2d16
  - unified-headless-wrapper-builder:uhw_kernel.cli.get_socket_path@5b13b05616
  - unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel@e66c048e6c
  - unified-headless-wrapper-builder:uhw_kernel.cli.print_refusal@41116e2ec6
  - unified-headless-wrapper-builder:uhw_kernel.cli.format_row@0c5a0287ad
  - unified-headless-wrapper-builder:uhw_kernel.cli.flatten_status@1ddd63ee39
  - unified-headless-wrapper-builder:uhw_kernel.cli.read_options@6f5c25b9eb
  - unified-headless-wrapper-builder:uhw_kernel.cli.build_spawn_body@b6ad671e7b
  - unified-headless-wrapper-builder:uhw_kernel.cli.spawn_personas@1208f25e1f
  - unified-headless-wrapper-builder:uhw_kernel.cli.send_message@38ff1f5822
  - unified-headless-wrapper-builder:uhw_kernel.cli.list_personas@b178a6b446
  - unified-headless-wrapper-builder:uhw_kernel.cli.stop_persona@1306272758
  - unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona@91fb135e93
  - unified-headless-wrapper-builder:uhw_kernel.cli.show_status@9e8ae2c9ed
  - unified-headless-wrapper-builder:uhw_kernel.cli.watch_persona@bd7aa873b8
  - unified-headless-wrapper-builder:uhw_kernel.cli.run_kernel@d1ec3c84c6
  - unified-headless-wrapper-builder:uhw_kernel.cli.main@13d8f99fad
---
# Kernel command line

`uhw_kernel.cli` is the `lupin` command line for the kernel. It talks to the running kernel over its Unix socket. See [[uhw-kernel-cli-jobs]] for job commands.

- `main` dispatches a command and returns exit code 0, 1, 2 or 3. It prints the usage text when the command is not one.
- `UsageError` means the command line is not a command. `Unreachable` means the kernel cannot be reached or is not ready.
- `build_refusal_line` returns `lupin: <the error's own words>` with its exit code; `print_refusal` prints it to standard error.
- `read_options` splits arguments into positional words and option values.
- `get_socket_path` returns `LUPIN_KERNEL_SOCKET` if set, else `~/.lupin/kernel/kernel.sock`. `call_kernel` sends one HTTP request over it and returns the status and JSON.
- `run_kernel` serves the kernel in this process through `uhw_kernel.__main__.run_service`.
- `spawn_personas` spawns from a manifest or role with a fresh key; `--wait N` waits for each row. `build_spawn_body` builds the body.
- `send_message` posts a message to a persona (`--urgent`, `--json`, `--channel`).
- `list_personas` and `format_row` print one line per persona, ending with its pressure status. `stop_persona` sends the dismissal.
- `respin_persona` re-spins a persona (`--now`, `--json`). It waits for the persona's turn to end unless `--now` cuts the turn, and says so when the persona is busy.
- `watch_persona` tails a persona's log; `--no-follow` prints and exits.
- `show_status` prints the status page as `name value` lines, using `flatten_status`. On a host that cannot make scopes it prints the one sentence of `caller_word` first.
