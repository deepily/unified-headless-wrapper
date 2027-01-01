# Reuse records of the older functions of `caller_word`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `caller_word.build_start_lines`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: RELATED :: finds the fact it takes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_record :: RELATED :: builds the audit record of the same fact, not the printed lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.cli.show_status :: RELATED :: prints these lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.pyramid.find_first_sentence :: UNRELATED :: does not build the start lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not build the start lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.judge_restart :: UNRELATED :: does not build the start lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: UNRELATED :: does not build the start lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build the start lines
SEARCHED unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: rs-f1f60c1a7d :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence :: UNRELATED :: does not build the start lines
RULING unified-headless-wrapper-builder:uhw_kernel.caller_word.build_start_lines :: DISTINCT it returns the sentence printed on a host that cannot make scopes :: reuse-receipt: a0347dc6d7db61f5 :: search: rs-f1f60c1a7d
REUSE-OUTCOME a0347dc6d7db61f5 :: rs-f1f60c1a7d :: WROTE_NEW gives a list of that sentence or an empty list :: 9da055ed-3038-441d-875a-019d134a56eb#older-functions
```
