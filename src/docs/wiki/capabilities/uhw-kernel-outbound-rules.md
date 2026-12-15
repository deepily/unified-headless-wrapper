---
capability: uhw-kernel-outbound-rules
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.outbound_rules.get_level_of_voice_posted@d219642f3b
  - unified-headless-wrapper-builder:uhw_kernel.outbound_rules.resolve_documents@dd91ea143b
  - unified-headless-wrapper-builder:uhw_kernel.outbound_rules.decide_rerun@977b457481
  - unified-headless-wrapper-builder:uhw_kernel.outbound_rules.may_restart_test_server@cf05d577df
---
# Outbound rules

`uhw_kernel.outbound_rules` holds small decisions about what the kernel sends out and what the test VM may redo.

- `get_level_of_voice_posted` returns the info level when Lupin answered the post with a status from 200 to 299. Otherwise it returns the notice level.
- `resolve_documents` resolves the outbound documents mode from the `kernel voice out documents` word and a check that both folders are writable. It returns the mode, whether it refused, and why.
- `decide_rerun` returns True only for a refused or reset connection to Lupin's test server that has not yet been rerun.
- `may_restart_test_server` returns True only when nobody else has a job in flight and no deploy is recreating the server.
