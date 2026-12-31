---
capability: uhw-kernel-box-host-check
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting@b85ac4bf38
  - unified-headless-wrapper-builder:uhw_kernel.box_host_check.find_hidden_name_fault@373d6a708b
---
# The install check of the names the box hides

The box cannot bind over a symbolic link, so a link at a name it hides would refuse every boxed launch. `uhw_kernel.box_host_check` asks the trust gate's `list_hidden_paths` at install time and copies no list. The install script `install-lupin-kernel.sh` runs it; see [[uhw-kernel-launch-box]] for the box itself.

- `read_key_file_setting` reads `kernel lupin key file` of one settings block, with the kernel's own reader.
- `find_hidden_name_fault` returns None when the trust gate lists the hidden paths.
- Otherwise it returns one line: the gate's refusal, which names every link, or why the check could not be made.
- A host has no persona at install, so lupin's checkout stands for both the main checkout and the worktree.
- Run as a program, it prints the fault to standard error and exits with status 3.
- It does not see a link in a persona's worktree key folder, a name not yet there, or a link made after the install.
