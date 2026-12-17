---
capability: uhw-kernel-quota-turn-lines
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_own_turn_block@c976a0ff7f
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_quota_restored_block@cf149d2759
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_sign_in_restored_block@4a48226653
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_manager_quota_block@121f3541fa
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_pool_blocked_card@a29c68d377
  - unified-headless-wrapper-builder:uhw_kernel.quota_turn.build_pool_reopened_card@a9492e6fef
---
# A turn that meets an exhausted quota: the words

These functions of `uhw_kernel.quota_turn` build the blocks and cards that tell of a quota block. Every time arrives already in words. The decisions are on [[uhw-kernel-quota-turn]].

- `build_own_turn_block` builds a kernel block about the persona's own turn: a short head with no comma, then a sentence. It raises `ValueError` for a comma in the head. When a message was cut, it repeats that message after the sentence.
- `build_quota_restored_block` builds the line that reopens a turn stopped at the limit. It names the allowance in words and gives no pool key.
- `build_sign_in_restored_block` builds the line for a restored sign-in. The message is repeated only when a turn was cut.
- `build_manager_quota_block` builds a manager's line about an exhausted allowance, naming its waiting reports. It raises `ValueError` when there is none. Its head has no persona.
- `build_pool_blocked_card` builds the one high-priority alert card for an exhausted pool. The count is every running persona on the allowance.
- `build_pool_reopened_card` builds the one low-priority info card for a reopened pool.
