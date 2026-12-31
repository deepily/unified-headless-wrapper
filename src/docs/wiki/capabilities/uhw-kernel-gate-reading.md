---
capability: uhw-kernel-gate-reading
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading@b64cd9c3d7
  - unified-headless-wrapper-builder:uhw_kernel.gate_reading.WitnessFailed@f69eea3d43
---
# Reading and matching one gate call by the trust gate

`uhw_kernel.gate_reading` reads a call's command lines and matches them with the trust gate, once for each call and before the gate decides, within one budget. The string reader needs none of it. The records and the guard are in [[uhw-kernel-gate-reader]] and [[uhw-kernel-gate-reader-guard]]; the route that calls it is in [[uhw-kernel-control-api]].

- `GateReading` holds the trust gate's reader and rules as the gate route calls them, for one run of the kernel. It holds two pools: the deciding pool and the witness's. It exists only under `observe` and `acts`. Its `decides` and `witness` are the two readers `choose_readers` names.
- `judge_call` reads and matches every command line of a call under the `acts` setting, within one budget. It returns the call with one list of acts for each line, and the matches joined across the lines.
- `judge_file_call` puts each write or edit of a call to the trust gate's `match_file_call`, under `observe` and `acts`. It has its own budget, apart from `judge_call`'s. Its matches join the deciding table, under `observe` too.
- A `match_file_call` that is missing, raises, is late or answers wrongly gives one match of `gate_rules_failed`. `match_file_shape` makes the one call for one write or edit.
- A line over the byte cap becomes one opaque act and is not given to the reader, but `match_acts` is still called on it. A line the budget does not reach becomes one opaque act, and neither function is called for it. A line that is not blank and reads to an empty list becomes one opaque act for the whole line, with `NO_COMMAND`. That holds under `acts` and under `observe`. A blank line keeps its empty list. A line whose rules are not asked for want of time gets one match of `gate_rules_failed`, with `NOT_ASKED`.
- `build_bounds` builds the persona's `PersonaBounds` for one call. `is_too_long` says whether a line is over the cap, counted in bytes of UTF-8.
- `report_stuck` says once, for a run of the kernel, that every deciding worker is held. It writes one `gate.reader_stuck` record and posts one high-priority alert card. The card says every shell command is refused until the kernel is restarted.
- `start_witness` starts the witness of a decided call as a task of the kernel and holds the task until it ends. The route starts it after the reply is sent.
- `run_witness` judges the call as the other setting would, on its own pool within its own budget. Under `observe`, the witness also calls `match_file_call` for each write or edit.
- A difference in the deciding rule or its mode, or a witness that fails, writes one `gate.reader_disagreement` to the persona's log. It carries the call id and the arguments' hash and no text. Agreement writes nothing.
- The witness opens no ticket, settles nothing, writes no call record and decides nothing.
- `find_witness_verdict` returns the witness's rule and mode on the witness's thread. Under `acts` it uses the string reader and the strings table; under `observe` it uses the trust gate's reader, the `acts` table and the matches. It raises `WitnessFailed` for a wrong return from the trust gate. Under `observe` it also raises it for a line over the cap, since the cap guards only the trust gate's reader.
- `WitnessFailed` is raised when the witness cannot judge the call; its message says why.
