# Reuse records of the older functions of `kernel_clock`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `kernel_clock.get_dotted_names`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_import_targets :: RELATED :: gives the targets it reads
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not resolve dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.parse_model_list :: UNRELATED :: does not resolve dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_broadcast_from_frame :: UNRELATED :: does not resolve dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.socket_admission.takes_live_answer :: UNRELATED :: does not resolve dotted names
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: rs-91cfa7f690 :: unified-headless-wrapper-builder:uhw_kernel.control_api.create_application :: UNRELATED :: does not resolve dotted names
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_clock.get_dotted_names :: DISTINCT it resolves a syntax node's dotted names through the imports, which no other function does :: reuse-receipt: bb189a1fdeedcc13 :: search: rs-91cfa7f690
REUSE-OUTCOME bb189a1fdeedcc13 :: rs-91cfa7f690 :: WROTE_NEW returns every name the node may stand for :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
