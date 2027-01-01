---
capability: uhw-kernel-rendered-places
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.rendered_places.RenderRefused@812913cb75
  - unified-headless-wrapper-builder:uhw_kernel.rendered_places.list_rendered_places@a146bf1cd9
  - unified-headless-wrapper-builder:uhw_kernel.rendered_places.write_whole_file@2b57c18e58
  - unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_entry@ab188c1da1
  - unified-headless-wrapper-builder:uhw_kernel.rendered_places.find_kind_words@e3c9bbe910
  - unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_plain_text@c87b590bba
  - unified-headless-wrapper-builder:uhw_kernel.rendered_places.read_mandates@e814d711f1
  - unified-headless-wrapper-builder:uhw_kernel.rendered_places.open_folder@c16509d5ab
  - unified-headless-wrapper-builder:uhw_kernel.rendered_places.refuse_filled_folders@497c9400e8
  - unified-headless-wrapper-builder:uhw_kernel.rendered_places.refuse_failed_write@be2d2998c9
  - unified-headless-wrapper-builder:uhw_kernel.rendered_places.render_worktree@b89e73fc3d
---
# What the kernel renders into a worktree

`uhw_kernel.rendered_places` writes the kernel's files into a persona's worktree and reads its mandates. The places are `.agents`, `AGENTS.md`, `.agent`, `_agents` and `_agent`, and the tool gate holds them. See [[uhw-kernel-launch]] for the caller.

- `list_rendered_places` returns those five paths inside one worktree. It reads no file.
- `write_whole_file` writes a file whole. Without `keep_existing` it writes a temporary file with a random name and renames it over the target, replacing a link there. A failed write removes that file.
- With `keep_existing` it writes a file with no name (`O_TMPFILE`) and then links it to the name, so the file never has two. Nothing there is replaced or followed, a taken name raises `FileExistsError`, and a filesystem without unnamed files raises `OSError`.
- The inbox ledger, the job runs, the manifest, the engine settings, the launch files and the machine-wide hook file of [[uhw-kernel-engine-account-host]] are written with it.
- `render_worktree` looks at every folder and file that stands already before it writes or makes anything. It opens folders without following a link and works through those open folders.
- It leaves `.agent`, `_agents` and `_agent` existing and empty, and writes each file whole. A folder moved or replaced during the writes, or a kept folder filled, refuses the launch.
- It does not check the worktree itself for a link.
- `read_entry` returns a name's status in an open folder, no link followed, or None. `find_kind_words` names what an entry is when it is not a plain file.
- `open_folder` opens a folder inside an open one, or returns None when the name is absent. It refuses a link, anything else that is not a folder, and a folder it cannot open.
- `refuse_filled_folders` refuses when a folder kept empty holds anything or cannot be listed. It removes nothing.
- `refuse_failed_write` turns an `OSError` inside its block into a refusal.
- `read_mandates` returns the texts of `CLAUDE.md` and `CLAUDE.local.md` that exist, in that order.
- `read_plain_text` reads one of them only when it is a plain UTF-8 file. It follows no link and waits for no pipe, and its refusal holds nothing of the file's content.
- `RenderRefused` carries the refusal's sentence, which names the path.
