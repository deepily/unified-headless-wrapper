# Reuse records of the older functions of `worktree`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `worktree.append_exclude_patterns`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.append_exclude_patterns :: rs-6e1910a9f7 :: unified-headless-wrapper-builder:uhw_kernel.worktree.run_git :: RELATED :: Runs the git query it makes.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.append_exclude_patterns :: rs-6e1910a9f7 :: unified-headless-wrapper-builder:uhw_kernel.rendered_places.list_rendered_places :: UNRELATED :: Places, sessions and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.append_exclude_patterns :: rs-6e1910a9f7 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_session :: UNRELATED :: Places, sessions and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.append_exclude_patterns :: rs-6e1910a9f7 :: unified-headless-wrapper-builder:uhw_kernel.lifecycle.read_newest_memento_times :: UNRELATED :: Places, sessions and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.append_exclude_patterns :: rs-6e1910a9f7 :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_service :: UNRELATED :: Places, sessions and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.append_exclude_patterns :: rs-6e1910a9f7 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.prepare_service :: UNRELATED :: Places, sessions and service work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.append_exclude_patterns :: rs-6e1910a9f7 :: unified-headless-wrapper-builder:uhw_kernel.trial_runner.TrialRunner.read_evidence :: UNRELATED :: Places, sessions and service work.
RULING unified-headless-wrapper-builder:uhw_kernel.worktree.append_exclude_patterns :: DISTINCT It appends the missing kernel patterns to the repository's shared exclude file. :: reuse-receipt: 82c588b88204be37 :: search: rs-6e1910a9f7
REUSE-OUTCOME 82c588b88204be37 :: rs-6e1910a9f7 :: WROTE_NEW the exclude patterns of the kernel's files :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `worktree.find_base_commit`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.find_base_commit :: rs-95a4bce0cf :: unified-headless-wrapper-builder:uhw_kernel.worktree.run_git :: RELATED :: Runs the git command.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.find_base_commit :: rs-95a4bce0cf :: unified-headless-wrapper-builder:uhw_kernel.worktree.create_worktree :: RELATED :: Creates the worktree that is listed here.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.find_base_commit :: rs-95a4bce0cf :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.find_main_checkout_of :: UNRELATED :: Host and gate work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.find_base_commit :: rs-95a4bce0cf :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.__init__ :: UNRELATED :: Host and gate work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.find_base_commit :: rs-95a4bce0cf :: unified-headless-wrapper-builder:uhw_kernel.gate_reading.GateReading.__init__ :: UNRELATED :: Host and gate work.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.worktree.find_base_commit :: rs-95a4bce0cf :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_box :: UNRELATED :: Host and gate work.
RULING unified-headless-wrapper-builder:uhw_kernel.worktree.find_base_commit :: DISTINCT It reads a worktree's head from the main checkout's porcelain list. :: reuse-receipt: 26b11fc2dfc4d4e1 :: search: rs-95a4bce0cf
REUSE-OUTCOME 26b11fc2dfc4d4e1 :: rs-95a4bce0cf :: WROTE_NEW the base commit of a worktree :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
