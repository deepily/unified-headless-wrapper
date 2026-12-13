# UHW · trust gate · design and register

**As of:** 2026-12-13. The trust gate's master document, in the place the framework holds for the kernel. Its keys carry the prefix `TG-` (decisions `TG-Dn`, open items `TG-Tn`), so they never collide with the framework's D, T and C keys; the single letter G is taken by the gate G1. As everywhere in UHW, a key never travels bare: in a message or a narrative the ruling or item is named in words, and the key is written beside the name in a glossary.

The design is not yet written. Its source is `narratives/2026.12.13-revised-recommendations.md` (recommendations, not rulings). Each section below is filled as its item is ruled.

## 1. Decisions

| Key | Name | Ruling | Where decided |
|---|---|---|---|
| TG-D1 | The trust gate's own planning root | A second planning root at `src/rnd/v0.0.1/trust-gate/`, with its own status page, register (prefix `TG-`) and row sequence. The ruling protocol applies unchanged; the planning root is the folder whose status page the session opened | 2026-12-13, `src/rnd/v0.0.1/narratives/2026.12.13-trust-gate-beside-the-kernel.md` |
| TG-D2 | The trust gate's code location | A sibling package, `src/uhw_trust_gate/`, with its own `BUILD.md` and `tests/`. The kernel may import it; it never imports `uhw_kernel` or lupin; a census test guards each direction | the same |
| TG-D3 | The trust gate's builder | A second builder clone, `/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder`, a sparse checkout under its own loader (`04-trust-gate-builder-loader.md`), persona and task-store project (`unified-headless-wrapper-trust-gate`), on the same branch as the kernel with disjoint write paths; each clone's check fails a commit outside its write path. The kernel builder's one-session rule (row 95) holds inside each clone | the same |
| TG-D4 | Where the two streams meet | A planning-owned contract, `trust-gate.contract-1`, versioned like `control-api.contract-1.json`. The kernel builder writes the call sites (the reader, the launch wrap, the scope export); the trust-gate builder writes the implementations; each tests against a fake of the other. A lupin INI key chooses the reader: `kernel gate reader = strings`, then `observe`, then `acts`. As of `28904ce` the reader's seam is `command_parts.list_judged_parts( line )`, the one function every command rule reads | the same; the seam's location confirmed after the ruling |
| TG-D5 | The relocation target | A sibling in lupin, `src/lupin_trust_gate/`, moved in the same relocation as the kernel; the relocation's exit covers it | the same |
| TG-D6 | Which trust-gate details keep their own click | Own click: the reader contract; which acts each rule matches and its mode; the refusal texts; what makes an act opaque and what an opaque act does; the box's writable and hidden lists; the promotion bar. Stage batch: entries of the prefix table and the per-program argument grammar that follow a ruled principle, except an entry that changes which program a rule sees; the test corpus's contents; internal names; log formats | the same |

## 2. Open items

| Key | Name | What it settles | Waits on |
|---|---|---|---|
| TG-T1 | The reader contract | `trust-gate.contract-1`: the reader's signature (a command line and a worktree in, a list of acts out), the act's fields, the approval key, the box's launch-line builder, the scope records the kernel exposes, the INI key's three values | nothing; first |
| TG-T2 | The act parser in observe | a tree-sitter-bash reader into acts, run beside `command_parts.py` until the two disagree only where the parser is right; what an opaque act does before the ticket store exists | TG-T1 |
| TG-T3 | The box | a bubblewrap launch per engine (writable: own worktree, `/tmp`, engine state, the main repository's `.git`; hidden: key files); the launch refuses when the box cannot be built; kernel snapshot refs before discards inside the worktree | TG-T1 |
| TG-T4 | Scope from the kernel's records | owned processes, worktree and branch as rule inputs | TG-T1, TG-T2 |
| TG-T5 | The judge, as an ask category of lupin's prediction engine | the kernel's row 348 answered and built: approval tickets forecast in shadow, a decision-model challenger, promotion per rule; never above a never-allow rule; the human through the notifications API whenever unsure | the kernel's ticket store; a lupin ticket (trust-gate row 6) |
| TG-T6 | The evaluation corpus and the promotion bar | the labelled corpus and its four measures; the bar itself is the kernel's T29 (the learner's promotion floor) | TG-T5 |

## Glossary

| Name | Register entry |
|---|---|
| the code-location ruling and its Phase 1 amendment | D38, D45 (framework) |
| the one-session rule for the builder clone | row 95 (kernel status page) |
| whether a specialised model judges for the gate | row 348 (kernel status page) |
| the learner's promotion floor | T29 (framework) |
| ticketed asks, the ticket store | D37 (framework) |
| the tool gate, phase 5 | Kernel-6 |
