# Reuse records of the older functions of `shim.jetski_family_hook`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `shim.jetski_family_hook.answer_self_test`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.main :: RELATED :: Prints it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.find_shim_refusal :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.run :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.cli.call_kernel :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.is_self_test_answer :: RELATED :: Judges whether a run printed it.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.restart_guard.list_holds :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.refuse_broken_shim :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.lupin_listener.BaseWebSocketListener._connect_and_listen :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply :: UNRELATED :: Launch checks, requests and wiring.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: rs-63ef3f52a3 :: unified-headless-wrapper-builder:uhw_kernel.lupin_client.read_approver_accounts :: UNRELATED :: Launch checks, requests and wiring.
RULING unified-headless-wrapper-builder:uhw_kernel.shim.jetski_family_hook.answer_self_test :: DISTINCT It returns the JSON text of the self-test answer. :: reuse-receipt: 9a3e32795f37fb07 :: search: rs-63ef3f52a3
REUSE-OUTCOME 9a3e32795f37fb07 :: rs-63ef3f52a3 :: WROTE_NEW the shim's self-test output :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
