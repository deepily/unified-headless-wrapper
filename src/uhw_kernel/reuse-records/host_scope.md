# Reuse records of the older functions of `host_scope`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `host_scope.find_host_can_scope`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: rs-7fb906ff41 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.run_process :: UNRELATED :: does not test whether the host can make scopes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: rs-7fb906ff41 :: unified-headless-wrapper-builder:uhw_kernel.__main__.main :: UNRELATED :: does not test whether the host can make scopes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: rs-7fb906ff41 :: unified-headless-wrapper-builder:uhw_kernel.scope_ending.end_scopes_at_start :: UNRELATED :: does not test whether the host can make scopes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: rs-7fb906ff41 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.classify_error :: UNRELATED :: does not test whether the host can make scopes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: rs-7fb906ff41 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: does not test whether the host can make scopes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: rs-7fb906ff41 :: unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start :: UNRELATED :: does not test whether the host can make scopes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: rs-7fb906ff41 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not test whether the host can make scopes
SEARCHED unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: rs-7fb906ff41 :: unified-headless-wrapper-builder:uhw_kernel.cli.read_options :: UNRELATED :: does not test whether the host can make scopes
RULING unified-headless-wrapper-builder:uhw_kernel.host_scope.find_host_can_scope :: DISTINCT it tests for systemd-run on the path, which no other function does :: reuse-receipt: f7c135e3de68f61b :: search: rs-7fb906ff41
REUSE-OUTCOME f7c135e3de68f61b :: rs-7fb906ff41 :: WROTE_NEW returns True when the program is found :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
