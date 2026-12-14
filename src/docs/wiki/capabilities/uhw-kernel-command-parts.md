---
capability: uhw-kernel-command-parts
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.find_closing@db7307bd9e
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.split_outside_quotes@1c5d295c5c
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.split_words@5568075433
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.list_program_words@93ba6364d3
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.find_shell_text@84d7695414
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.list_handed_texts@23d1095851
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.list_judged_parts@4f6286acd5
  - unified-headless-wrapper-builder:uhw_kernel.command_parts.list_programs@36e17b61c0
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
