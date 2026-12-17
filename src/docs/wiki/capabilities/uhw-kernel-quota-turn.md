---
capability: uhw-kernel-quota-turn
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.QuotaActs@c9d53adae8
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.apply_short_reset_rule@ce0dff8626
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.decide_quota_acts@6948c5319a
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.decide_after_error_result@4af0e4a033
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.is_result_posted@3c18bc723d
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.is_quota_hold_due@0f76a89a3b
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.is_running@e3028da96e
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.list_waiting@ee17abad45
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.group_waiting_reports@43a3f788ee
---
# A turn that meets an exhausted quota: the decisions

`uhw_kernel.quota_turn` is pure. It uses the standard library only and reads no file and no clock. The session and the host call it and do the writing. The words it builds are on [[uhw-kernel-quota-turn-lines]].

- `QuotaActs` is what the kernel does for one such turn. It says whether to interrupt the engine. In both cases the message is kept, no crash is counted and nothing is launched.
- `apply_short_reset_rule` reads an exhausted quota with a stated reset under 60 seconds as a rate limit, returned with no reset. Every other pair is returned as it came.
- `decide_quota_acts` says what the kernel does at the first error classed as an exhausted quota. A living engine still in its turn is interrupted. One that has ended, or ends in the wait, is not.
- `decide_after_error_result` says what follows an error result: `error_exit` when the engine has ended, `wait` for two seconds while it is alive, then `carry_on`.
- `is_result_posted` says whether a result is posted as the reply. A success is. An interrupted result is not. An error is, unless it is classed as an exhausted quota or a lapsed sign-in.
- `is_quota_hold_due` says whether the stated reset has come.
- `is_running` says whether a row's persona is neither hibernated nor closed.
- `list_waiting` lists the running personas that draw on one allowance, in roster order.
- `group_waiting_reports` groups those personas by their manager. A manager with no waiting report has no entry.
