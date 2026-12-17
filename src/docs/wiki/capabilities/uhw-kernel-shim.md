---
capability: uhw-kernel-shim
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.DeadlineReached@4d2decc7f2
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline@b56fd0523b
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy@c181ea80f8
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt@a6ac05060e
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer@bb0dde0594
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict@192727fb8d
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict@fddf9a3462
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_client_header@ead2da66d6
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request@c1314c0310
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer@8f96fea797
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run@9115d5e140
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket@50db36cf9d
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main@072d0a202a
---
# The hook shim's call to the gate

`uhw_kernel.shim.jetski_family_hook` is the one file the engine runs as its PreToolUse hook. It uses only the standard library, asks `POST /gate` over the kernel's Unix socket, prints one verdict and exits 0. Its kept lines and the functions the kernel calls are on [[uhw-kernel-shim-kernel-side]].

- `DeadlineReached` is raised by the shim's own alarm.
- `get_shim_deadline` gives the seconds by which a verdict is printed.
- `read_policy` returns the retry seconds and decision; anything unreadable gives no wait and `deny`.
- `classify_attempt` sorts an attempt as answered, retry or unreachable.
- `await_answer` retries inside the window, then lets the policy decide.
- `build_verdict` builds the printed object, never an empty one.
- `build_policy_verdict` allows only when the decision is exactly `allow`.
- `build_client_header` builds the `Lupin-Client` header.
- `build_request` builds the headers and body of `POST /gate`.
- `read_gate_answer` reads allow and reason, or None.
- `run` runs the whole body inside one handler.
- `send_over_socket` sends one request over the socket: `POST /gate` by default, or the probe's `GET /health`.
- `main` prints one line and returns 0. With `--self-test` it prints the self-test answer. With `--probe` as well, it prints it only when the kernel's socket answers `GET /health` with 200, else `unreachable`.
