---
capability: uhw-kernel-quota-keeper
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper@172c92e8d3
  - unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.declare_exhaustion@f5969a2f2c
  - unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.gate@34a7f95d33
  - unified-headless-wrapper-builder:uhw_kernel.quota_keeper.QuotaKeeper.is_hold_over@cc34ca09a9
---
# The quota keeper: blocks, sign-in holds and the reserve

`uhw_kernel.quota_keeper` connects the engine account to the turns. A `QuotaKeeper` is the host's one keeper for its one engine account. A session asks it what an error means and declares an exhausted allowance to it. The pure parts are in [[uhw-kernel-quota-turn]] and [[uhw-kernel-engine-account]].

- `QuotaKeeper` keeps the account's blocks and tells of them once for each allowance and block. The host's pass asks it which held personas are due to return.
- `BLOCKED_STATES` maps a held launch's cause to the row's state: `quota` to `quota_blocked`, and `login` to `login_held`.
- `find_pool` finds the allowance a model draws on. `get_pool_words` gives its name in words.
- `get_moment`, `get_time_words` and `get_clock_words` give times in the application's zone, in words, and as the head of a block.
- `classify` classes an error as the kernel acts on it. A stated reset under 60 seconds reads as a rate limit.
- `confirm_lapse` reads the meter once after a sign-in error. It returns True when the sign-in is lapsed.
- `note_result` counts a bare 429 at a turn's result and clears the count at a good turn. At the second in a row, while the meter shows allowance, it returns the data of `engine.refused_repeat`.
- `declare_exhaustion` records an exhausted allowance met by one persona. It blocks the pool until the reset, never shortened. The first persona of a block also gives the pool's card and a line to each manager.
- `list_roster` lists the rows in the form the quota's words read. `tell_block` writes `engine.pool_blocked`, posts the card and queues each manager's line. A failed delivery writes `advice.undelivered`.
- `try_card` hands a card to the writer, and a failure writes `advice.undelivered`.
- `restore_blocks` takes back the blocks the rows hold after a kernel start. Nothing is told again.
- `reopen_due_pools` reopens every pool whose block has ended. It writes one `engine.pool_reopened` each, and posts one low card for a long block.
- `get_next_reset` gives the earliest block's end, or None.
- `gate` decides whether a persona of a role and model may start a turn now.
- `build_restored_block` builds the line that reopens a held persona's turn. `is_hold_over` says whether a held row may return.
