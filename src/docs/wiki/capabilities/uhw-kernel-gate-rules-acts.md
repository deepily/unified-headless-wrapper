---
capability: uhw-kernel-gate-rules-acts
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_shape_acts@24c2f21a60
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.find_folder_of@37528168f4
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.list_line_rules@a1ea4085f8
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_match_rule@ccb7f9a114
  - unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_call_table@e50ba1f3d5
---
# The gate's table for one call under acts

`uhw_kernel.gate_rules` builds the table of rules for one call from the rules of the start and the trust gate's matches. See [[uhw-kernel-gate-rules]] for the call and [[uhw-kernel-gate-reader]] for the matches.

- `list_shape_acts` returns each judged shape of a call with its acts, in order. A `shell` shape with a command line carries that line's acts. Every other shape carries none.
- `find_folder_of` returns the call's own folder, or else the workspace given.
- `list_line_rules` returns the kernel's line rules and whether `match_acts` is called, for a deciding reader. Under `strings` it returns all eight and the trust gate is not called. Under `acts` it returns the five that are not stood in for.
- `build_match_rule` builds the rule of the table that stands for one trust gate match. It holds the match's own text and key. An ask match with a ticket store is consulted by the match's key.
- `build_call_table` builds one call's table: the rules of the start, then one rule for each match. The start's rules come first.
- A call that carries a command line and no acts is a fault of the kernel. The rule `gate_rules_failed` then joins the table.
