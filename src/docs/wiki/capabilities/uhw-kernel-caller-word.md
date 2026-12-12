---
capability: uhw-kernel-caller-word
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines@1660664204
  - unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record@1f22d59271
  - unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record@5599eb26e8
  - unified-headless-wrapper-builder:uhw_kernel.caller_word.find_refused_pair@89d12949e8
  - unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope@939c282d1e
---
# A caller's word, said plainly

`caller_word` holds the one sentence a host that cannot make scopes says about itself. `host_scope` holds the one test for whether a host can make scopes.

## What it holds
- `find_host_can_scope` is true when `systemd-run` is installed. The start and `PersonaHost.use_scope` both ask it.
- `build_start_lines` gives the sentence for standard error at a start, and for the first line of `lupin kernel status`. It gives nothing on a host that makes scopes.
- `build_start_record` gives the `kernel.callers_asserted` record for the kernel's log, or nothing on a host that makes scopes.
- `mark_record` adds `caller_identity` (`witnessed`, `asserted` or `declared`) to a record of a call.
- `find_refused_pair` refuses `kernel gate unreachable decision = allow` on a host class that requires every safeguard, naming both settings. `check_relations` calls it.

The operator's notes are `src/uhw_kernel/docs/operating-the-kernel.md`.
