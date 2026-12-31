---
capability: uhw-kernel-gate-reader
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.Act@b21affc0ed
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.RuleMatch@e05ddd378c
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.PersonaBounds@057e2ba186
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.BoxFacts@7c54bd0328
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_type_word@c2214db325
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_record_differences@71d8d06909
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_setting_differences@799298bf8f
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences@96b7dda1e6
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_strings@2db766104b
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.read_acts@706e913da1
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_text_programs@0dd7491b45
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.build_opaque_act@aed64b7437
  - unified-headless-wrapper-builder:uhw_kernel.gate_reader.choose_readers@ef51498182
---
# The kernel's side of the trust gate's contract: records and readers

`uhw_kernel.gate_reader` is the kernel's call site of the trust gate's contract, `trust-gate.contract-1`, revision 5. It holds the kernel's own copy of the contract's records, so the kernel imports nothing from the trust gate for a record. It checks those copies against the contract file, and it offers the string reader that decides under the `strings` setting. The guard around the trust gate's functions is in [[uhw-kernel-gate-reader-guard]]; the per-call use of both is in [[uhw-kernel-gate-reading]].

## Records
- `Act` is one thing a command line does. It holds the text of one judged part, its words, the programs it may run and the paths it names. It also holds its redirected files, why the reader cannot see what runs, and its folder. Every field is required.
- `RuleMatch` is one rule of the trust gate that matched: the rule's name, its mode, its text and its key.
- `PersonaBounds` is what a persona may touch for one call. It holds the id, role, worktree, main checkout, home and key file. It also holds two functions, for the persona's own process numbers and the branch checked out, and the worktree's rendered places.
- `BoxFacts` is what the kernel knows at launch that the box is built from. It holds the worktree, main checkout, engine state, home and key file. It may also hold other engines' state, the persona's folder and the shared writable folders. It also holds the places the kernel renders into the worktree.
## The check against the contract file
- `read_type_word` returns the contract file's word for a field's annotation, or None when the annotation is outside its mapping.
- `list_record_differences` returns `fields of <record>` where the names or their order differ from the contract file, and `type of <record>.<field>` where a type differs.
- `list_setting_differences` returns `values of <setting>` and `default of <setting>` for the reader, box and shared-folders settings. It returns `reader modes` when the modes differ from the three the kernel holds.
- `list_contract_differences` returns every way the kernel differs from the file, in words. It checks the contract and revision, the records, the functions and the inputs of each. It checks the settings when they are given. It returns an empty list when the kernel agrees.
## The readers
- `read_strings` reads a command line with the kernel's own reader of text. It returns one `Act` for each judged part, with that part's words and programs and the folder given. Targets, redirects and the opaque reason are empty.
- `read_acts` is the contract's function as the kernel offers it. It is the string reader. Under `acts` the guard calls the trust gate's function instead.
- `list_text_programs` returns the programs a judged text may run, by their last path parts, from `command_parts.list_program_words`.
- `build_opaque_act` returns the one act that stands for a line the reader could not read. Its text is the line, its folder is the one given, and its other fields are empty. Its reason is never empty.
- `choose_readers` returns the deciding reader and the witness for a value of the reader setting. It raises `ValueError` for a value that is none of `strings`, `observe` and `acts`.
- Under `strings` the string reader decides and nothing witnesses. Under `observe` the string reader decides and the trust gate's witnesses. Under `acts` the trust gate decides and the string reader witnesses.
