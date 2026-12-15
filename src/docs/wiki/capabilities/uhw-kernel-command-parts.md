---
capability: uhw-kernel-command-parts
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.find_closing@6677a78d0a
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes@7e143e5dfd
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words@5783ca85b6
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words@20829fe19e
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text@a5bd6ca76d
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts@6356e5c830
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts@4f54497850
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs@26551ef835
---
# Which texts of a command line are judged

`uhw_kernel.command_parts` divides a command line for every command rule of [[uhw-kernel-gate-rules]]. Text run as a command is judged; text that is only quoted is not judged as a command of its own.

- `find_closing` finds the closer of a span.
- `split_outside_quotes` returns a line's parts and its substitutions.
- `split_words` returns a part's words without quotes.
- `list_program_words` returns each word that may be the program a part runs, with its arguments.
- `find_shell_text` returns the text a shell's `-c` hands it, or None.
- `list_handed_texts` returns what a part hands to a shell or `eval`.
- `list_judged_parts` returns every judged text, to any depth.
- `list_programs` returns every program the judged parts may run.
