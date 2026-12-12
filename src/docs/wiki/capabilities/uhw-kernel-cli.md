---
capability: uhw-kernel-cli
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.cli.UsageError@0a0374842f
  - unified-headless-wrapper-builder:uhw_kernel.cli.Unreachable@b166ba928b
  - unified-headless-wrapper-builder:uhw_kernel.cli.build_refusal_line@4caa22307c
  - unified-headless-wrapper-builder:uhw_kernel.cli.get_socket_path@6a7b6602dd
  - unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel@554daa4b5e
  - unified-headless-wrapper-builder:uhw_kernel.cli.print_refusal@f2fd7a961b
  - unified-headless-wrapper-builder:uhw_kernel.cli.format_row@8ffec8b741
  - unified-headless-wrapper-builder:uhw_kernel.cli.flatten_status@abb7b1b7f5
  - unified-headless-wrapper-builder:uhw_kernel.cli.read_options@3ffb5ee961
  - unified-headless-wrapper-builder:uhw_kernel.cli.build_spawn_body@402fac08aa
  - unified-headless-wrapper-builder:uhw_kernel.cli.spawn_personas@9a2ebe3b4b
  - unified-headless-wrapper-builder:uhw_kernel.cli.send_message@466c1b4355
  - unified-headless-wrapper-builder:uhw_kernel.cli.list_personas@149be658d4
  - unified-headless-wrapper-builder:uhw_kernel.cli.stop_persona@99b21edd9f
  - unified-headless-wrapper-builder:uhw_kernel.cli.respin_persona@93b159bf03
  - unified-headless-wrapper-builder:uhw_kernel.cli.show_status@6de15eb1be
  - unified-headless-wrapper-builder:uhw_kernel.cli.watch_persona@9a5945bf33
  - unified-headless-wrapper-builder:uhw_kernel.cli.run_kernel@7a4413a332
  - unified-headless-wrapper-builder:uhw_kernel.cli.main@7c2ae07277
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
- `list_personas` and `format_row` print one line per persona. `stop_persona` sends the dismissal.
- `respin_persona` re-spins a persona (`--now`, `--json`). It waits for the persona's turn to end unless `--now` cuts the turn, and says so when the persona is busy.
- `watch_persona` tails a persona's log; `--no-follow` prints and exits.
- `show_status` prints the status page as `name value` lines, using `flatten_status`. On a host that cannot make scopes it prints the one sentence of `caller_word` first.
