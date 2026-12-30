---
capability: uhw-kernel-worktree
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.worktree.run_git@ed2d9e57a6
  - unified-headless-wrapper-builder:uhw_kernel.worktree.remove_empty_folders@6524d3bf3e
  - unified-headless-wrapper-builder:uhw_kernel.worktree.append_exclude_patterns@db93381be3
  - unified-headless-wrapper-builder:uhw_kernel.worktree.create_worktree@ae8ba7e8ec
  - unified-headless-wrapper-builder:uhw_kernel.worktree.find_record_level@6ccd58aef1
  - unified-headless-wrapper-builder:uhw_kernel.worktree.build_record_fields@6c87c4834c
  - unified-headless-wrapper-builder:uhw_kernel.worktree.find_base_commit@4deb0b9148
---
# A persona's private git worktree

`uhw_kernel.worktree` keeps one git working tree per persona outside every repository, detached at the main checkout's `HEAD` and locked. It never changes the main checkout's working tree.

- `run_git` runs git in a folder and does not raise on failure.
- `remove_empty_folders` removes a folder and its empty parents below a stop.
- `append_exclude_patterns` takes the main checkout and adds the kernel-written files to `info/exclude` of the common git directory. Git reads that file for every linked tree. It runs git in the main checkout only and returns the lines it added.
- `find_base_commit` returns the commit a worktree stands at, read from the main checkout's `git worktree list --porcelain`. It returns the empty string when the list does not name the tree or git fails.
- `create_worktree` creates or reuses a persona's tree and runs its setup commands. It runs git in the main checkout only, never in the persona's tree. Its `base_commit` comes from `find_base_commit`, read after the setup steps.
- `find_record_level` gives `alert` for a refused tree or failed setup, else `info`.
- `build_record_fields` builds the fields of `provision.worktree`.
