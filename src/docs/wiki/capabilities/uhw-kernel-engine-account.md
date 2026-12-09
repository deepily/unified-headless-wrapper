---
capability: uhw-kernel-engine-account
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.EngineAccount@15c257aa28
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.QuotaPolicy@c8a536ede1
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.check_admission@02c7fe93ff
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.gate_turn@fe7c0d6ce4
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.name_clock@bb70c961de
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.get_pool_name@763e863384
  - unified-headless-wrapper-builder:uhw_kernel.engine_account.build_refusal_sentence@9567711c4d
---
# Engine account: state and admission decisions

`uhw_kernel.engine_account` models one engine's account without any process, clock or file work. [[uhw-kernel-engine-account-host]] runs the meter and feeds it. Unknown state never refuses a persona.

- `EngineAccount` holds the login state, the last meter read, pool blocks and refused-429 counts. `read_meter` fills it from a reply and a model list.
- `find_pool` returns the pool a model draws on. `note_unplaced_model` is true the first time a model is in no group.
- `get_remaining_fraction`, `get_lowest_bucket` and `get_pool_blocked_until` read the account. A noted exhaustion outranks the meter until its reset.
- `note_exhaustion` never shortens a block. `note_refused_429` is true on the second refusal in a row, and `note_good_turn` clears the count.
- `QuotaPolicy` carries the spawn floor, the reserve, the reserved roles, the reserve mode and the longest age of a meter read.
- `check_admission` returns `None` to admit, or a refusal for a lapsed login, a blocked pool, or a clock under the floor.
- A wake is never refused for a low meter. A missing or stale read admits.
- `gate_turn` returns `start`, `defer` or `would_defer` with a reason. A lapsed login or blocked pool defers every role.
- A clock under the reserve lets only reserved roles start. In observe mode the others return `would_defer` and still start.
- `get_pool_name` gives the name before "token buffet" from configuration, the meter's name without "Models", or the pool key.
- `name_clock` writes a whole-hour clock from 1 to 24 in words, and returns any other label unchanged.
- `build_refusal_sentence` builds the sentence a refused spawn carries. The percentage rounds down, and the refill time is added when known.
