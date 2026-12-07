---
capability: uhw-kernel
---

# The single-persona Lupin kernel

The package `src/uhw_kernel` runs personas on one host and connects each one to Lupin. It imports nothing from Lupin; `lupin_compat.py` is its boundary for what it would otherwise import.

| Area | Modules |
|---|---|
| Start and serve | `__main__`, `kernel_service`, `api`, `control_api`, `cli`, `credential_invariants` |
| Admission and capacity | `admission`, `capacity`, `engine_account`, `engine_account_host`, `deferred_wake` |
| Launch an engine | `launch`, `launch_mode`, `launch_environment`, `launch_outcome`, `manifest`, `worktree` |
| Run a persona | `session`, `persona_host`, `registry`, `turn_end`, `lifecycle`, `inbox`, `session_log` |
| Talk to Lupin | `lupin_connection`, `lupin_listener`, `lupin_sender`, `persona_socket`, `reply_post`, `card_poster`, `notifications` |

This is the wiki's first page. It pins no symbols yet, so the librarian will report the modules that need pages.
