# Reuse records of the older functions of `log.mapper`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `log.mapper.find_kinds_placed_twice`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: rs-030210742c :: unified-headless-wrapper-builder:uhw_kernel.control_api.identify_caller :: UNRELATED :: does not check the mapper's tables for overlap
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: rs-030210742c :: unified-headless-wrapper-builder:uhw_kernel.caller_word.mark_record :: UNRELATED :: does not check the mapper's tables for overlap
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: rs-030210742c :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not check the mapper's tables for overlap
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: rs-030210742c :: unified-headless-wrapper-builder:uhw_kernel.control_api.require_gate_caller :: UNRELATED :: does not check the mapper's tables for overlap
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: rs-030210742c :: unified-headless-wrapper-builder:uhw_kernel.launch.build_format_rules_version :: UNRELATED :: does not check the mapper's tables for overlap
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_kinds_placed_twice :: DISTINCT it finds kinds listed in more than one of the mapper's three places, and no candidate does :: reuse-receipt: a7706f78ae0547e7 :: search: rs-030210742c
REUSE-OUTCOME a7706f78ae0547e7 :: rs-030210742c :: WROTE_NEW returns them sorted :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `log.mapper.find_stray_kinds`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_unplaced_kinds :: RELATED :: finds accepted kinds that no table places
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.log.mapper.get_level :: UNRELATED :: does not find stray kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.control_api.build_error_response :: UNRELATED :: does not find stray kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: UNRELATED :: does not find stray kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start :: UNRELATED :: does not find stray kinds
SEARCHED unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: rs-b3567206b3 :: unified-headless-wrapper-builder:uhw_kernel.persona_name.get_display_name :: UNRELATED :: does not find stray kinds
RULING unified-headless-wrapper-builder:uhw_kernel.log.mapper.find_stray_kinds :: DISTINCT it finds placed kinds the log writer does not accept, the opposite difference from find_unplaced_kinds :: reuse-receipt: 08d9fd05509a5196 :: search: rs-b3567206b3
REUSE-OUTCOME 08d9fd05509a5196 :: rs-b3567206b3 :: WROTE_NEW returns the sorted placed kinds missing from the catalogue :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
