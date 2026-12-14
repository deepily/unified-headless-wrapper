---
capability: uhw-kernel-shim
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.DeadlineReached@e2157708f2
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.get_shim_deadline@f44e248ee7
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_policy@bb5499e638
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.classify_attempt@32963456c8
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.await_answer@9cf5f74fab
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_verdict@5183f4a10f
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_policy_verdict@de3b549d2e
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_client_header@ed21d9a426
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.build_request@650db9e1a6
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.read_gate_answer@2d7b940465
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run@f7839b600c
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.send_over_socket@78ed1468cb
  - unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main@39e3c2e389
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
- `send_over_socket` sends one request over the socket.
- `main` prints one line and returns 0.
