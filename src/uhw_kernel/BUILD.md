# Lupin kernel: build log

The builder's report to planning, newest entry first (`03-builder-loader.md`, "Reporting").

## 2026-12-01 18:20 · Phase 1 built: Kernel-1 green for phase 1's tests; the stop waits on planning's amendment

**Commit references.** The push's `git pull --rebase --autostash` replayed this phase's commits on top of planning's `058aa05` and flattened the merge commits. The pushed line runs from `e6ff667` (skeleton) to `8f9d486` (last code) and `9d293b8` (this entry); `src/uhw_kernel/` at `8f9d486` is identical to the local merge `41dc673` that was tested. Task-row receipts name the pre-push hashes, which remain on the local worker branches `wip-kernel-impl-1` and `wip-kernel-impl-2`.

**Result.** `env -u PYTHONPATH ../../.venv/bin/python -m pytest tests/ -q` from `src/uhw_kernel/` at `8f9d486` (tested at the local merge `41dc673`, and again after the push): **267 passed** (also 267 with this host's `PYTHONPATH` left on). Every phase 1 module is merged, and each passed the test reviewer before its merge.

**What still blocks the stop.** Planning's Phase 1 spec amendment (task row `2d61b618`), which records Rick's rulings of 2026-12-01. Steps A8 and A9 were built on those rulings before it landed, by Rick's word of 2026-12-01. `src/captures/t19_mvp_phase_modules_check.py --check` passes today against the current spec. It is run again once the amendment adds the layout lines for `redaction.py`, the config copy, its stand-in and `lupin_client.py`.

### Phase 1's 18 tests, and where each is proved

| Test | File | Tests in file |
|---|---|---|
| Voice-1 | `tests/test_pyramid.py` | 25 |
| Console-1 | `tests/test_log_mapper.py` | 38 |
| Console-3 | `tests/test_watch.py` | 11 |
| Log-1, Log-4 | `tests/test_session_log.py` | 20 |
| Tables-1, 2, 3, 5 | `tests/test_configuration_tables.py` (the spec's reference tests, under their own names) | 22 |
| TurnEnd-8, Configuration-copy-1 (the plan's own) | `tests/test_configuration_manager.py` | 8 |
| Splainer-1 | `tests/test_configuration_splainer.py` | 10 |
| Settings-1, 2, 3 | `tests/test_kernel_settings.py` | 32 |
| Quota-14 | `tests/test_engine_account_settings.py` | 22 (the plan says 26: four tests need `configuration_reread.py`, phase 2, and one needs `launch_environment.py` and `quota_settings.py`; they come with those modules) |
| Naming-1 | `tests/test_naming.py` | 7 (the plan says 24: the other 17 rule on lupin's side and stay with lupin's ratchet, as the naming spec's last test says) |
| Redaction-1 (the plan's own) | `tests/test_redaction.py` | 6 |

The modules' own unit tests: `test_events.py` 5, `test_jetski_family.py` 15, `test_launch_mode.py` 17, `test_reported_model.py` 19, `test_context_window_lookup.py` 9, `test_package.py` 1. A1's types and A2's launch line, frame and tables have only the builder's own tests, which the plan records as a gap.

**Review.** Mr Radio, the test reviewer, ran every branch with `PYTHONPATH` unset. He compared each copied reference file with its spec block: `launch_mode.py`, `reported_model.py`, `context_window_lookup.py`, `configuration_splainer.py`, `SECRET_SHAPES` and the config copy are byte-identical. He then planted mutations to show the tests can fail; every surviving mutation got a test before merge. Three fixes came out of review:
- `ResponsePyramid` gained its repair and document fields.
- The pyramid redacts the document when documents are off, verified by Maria with a mutation.
- A clean-interpreter test proves the config copy binds to the stand-in on any `PYTHONPATH`.

**Task rows finished:** A1, A2, A3, A4, A5, A6, A7, A8 and A9 under `epic:uhw-kernel-mvp`. The planning gate and the phase 1 stop stay open.

### Renamed, old beside new

| Where | Old | New |
|---|---|---|
| prototype | `Ev` | `EngineEvent` |
| prototype | `Ev.session` | `EngineEvent.conversation_id` |
| prototype | status `"ok"` | `"success"` (Phase 1 spec Section 4) |
| prototype | `argv( binary, model, role, conversation_id, mode )` | `build_launch_line` |
| prototype | `user_frame` | `build_user_frame` |
| prototype | `JetskiFamily.interrupt( rid )` | `build_interrupt_frame( request_number )` |
| prototype | `JetskiFamily.parse( e )` | `parse_frame( frame )` |
| prototype | `JetskiFamily.interrupt_mode = "signal"` | `INTERRUPT_SIGNAL`, `SUPPORTS_CONTROL_FRAME = False` |
| launch-mode tests | alias `lm` | `launch_mode` |
| credential exposure spec | `mark( m )` | `build_marker( match, kind )` |
| pyramid probe | `needs_repair( spoken )` | the field `ResponsePyramid.needs_repair` |
| pyramid probe | `SECTION_MARKER`, `MARKDOWN` | `MARKER_PATTERN`, `strip_spoken_syntax` |
| console spec mapper | `text_of`, `_one_line`, `_block`, `visible` | `get_text`, `_format_one_line`, `_build_block`, `is_visible` |
| console spec mapper | lambdas in `LEVELS` | `_level_of_pressure`, `_level_of_exit`, `_level_of_voice_result` |
| console spec watch | `log_dir`, `records`, `stderr_run` | `get_log_directory`, `read_records`, `stderr_count` |
| naming spec | `engine_names`, `violations_in` | `find_engine_names`, `find_violations_in` |
| tables spec | `_split` | `_split_row` |

Kept as written: the block field `ts`, which is lupin's wire shape for transcript blocks (log spec line 27, console spec line 31). The config copy is verbatim from lupin's deployed tree at commit `7601dd2b8f`, so the move can compare it.

### How the tests are run

`env -u PYTHONPATH ../../.venv/bin/python -m pytest tests/ -q` from `src/uhw_kernel/`. This host's shell sets `PYTHONPATH=/mnt/lupin-data/lupin/src`, which would let a test pass on lupin's own `cosa` package. The kernel imports nothing from lupin, so every gate run unsets it. `test_configuration_manager.py` also checks the binding in a clean interpreter.

### Placements moved (under decision 1, the inferred placements: a, plus b where shown)

- `context_window_lookup.py` and its 9 unit tests move from phase 2 to phase 1: `reported_model.py` (phase 1) imports it in its 19 unit tests. The file has no dependencies, so the move changes no design.

### Owed to planning

- The Phase 1 spec amendment for Rick's rulings of 2026-12-01 (task row `2d61b618`); its text is in `io/temp/2026.12.01-for-planning.md`.
- The framework's event table (`01-framework.md`, line 279) still names the kinds `tool_start` / `tool_end`; the Phase 1 spec's Section 4 says `tool` / `tool_done`, and the build follows the Phase 1 spec.
- The credential exposure spec redacts the serialized log line only, but its `ini_password` shape anchors at a line start, so a password inside a JSON string value never matches. The build also redacts each string value of `data` first. Planning should confirm, or amend the spec.
- The log spec's cap keeps "the first and last quarter". The build reads it as a quarter of the cap on each side, since a quarter of the field would exceed the cap. Planning should confirm the wording.
- Voice out spec, pyramid parsing: a document marker that comes before the abstract marker stays body text, so a literal line such as `<<<document transient` is spoken aloud. The build follows the spec's "body text" and "changes no word"; planning should say whether the marker line is dropped instead.
- Voice out spec, document naming: the slug is cut at 40 characters after the hyphen trim, so a file name can end `-.md`. The build follows the stated order of steps.
- `configuration_tables.py` still words one refusal `not one of the quantities [...]`: the row 145 amendment's single form names `kernel_settings`, `quota_settings` and `engine_account_settings`, not the tables. A ruling is needed.
- Is the AGY tool-table row `search_web` (labelled "fetch ... (search only)") the fetch tool? The build maps it to `other` and maps only `read_url_content` to fetch, pending planning's answer.
- The console spec's level table does not mention `session.launch_refused`; whether the watch shows it as an alert is open.

## 2026-12-01 17:45 · Phase 1 started (no gate yet)

- **Plan:** `src/rnd/v0.0.1/plans/reviews/stage-1/2026.12.01-plan-stage-1-kernel-1-and-kernel-2-reviewed.md`; task rows under the story `epic:uhw-kernel-mvp` (40 rows, approved by Rick).
- **Package skeleton:** `src/uhw_kernel/` with `pytest.ini`; `pytest tests/` from `src/uhw_kernel/` runs 1 test (the package imports).
- **Crew:** Rick allowed a small software team on 2026-12-01. Implementers work in their own worktrees, and only Maria merges and commits.
