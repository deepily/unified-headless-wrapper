# UHW · trust gate · status

**Read first in every trust-gate session; update last.** This page says where the trust gate's work stands and what is next. It holds no design: the register is `01-design.md` in this folder. It is the status page of a second planning root, ruled 2026-12-13 (the trust gate's own planning root, TG-D1). A trust-gate session opens here, reads only the top table of the kernel's status page (`src/rnd/v0.0.1/00-status.md`) to know the kernel's phase, and never writes the kernel's status page. A ruling that touches both streams is recorded in both roots, each pointing to the other.

## Where things stand (2026-12-13, afternoon)

| | |
|---|---|
| Phase | Planning opened. No code: `src/uhw_trust_gate/` does not exist yet. The kernel's gate (Kernel-6) reads command lines with `src/uhw_kernel/command_parts.py`, merged at `d2fc069`; that string reader stays in force under its TODO until this stream's reader is switched in |
| Decisions | TG-D1 to TG-D6 ruled 2026-12-13, six for six as recommended: how this stream is laid out beside the kernel (`src/rnd/v0.0.1/narratives/2026.12.13-trust-gate-beside-the-kernel.md`) |
| Open | TG-T1 (the reader contract) first; TG-T2 to TG-T6 behind it (`01-design.md`, Section 2). Whether a specialised model judges for the gate stays the kernel's row 348; its answer is built here, as TG-T5 |
| Design source | `narratives/2026.12.13-revised-recommendations.md` in this folder: recommendations, not rulings |
| Last session | 2026-12-13 (afternoon), from the laptop: the stream layout narrated and ruled; this planning root opened; the builder's loader drafted; the shared-file edits handed to the planning committee (`src/rnd/v0.0.1/handoffs/2026.12.13-the-trust-gate-stream-opens.md`) |

## Next three

1. **TG-T1, the reader contract** (`trust-gate.contract-1`): a narrative, then a walk-through. What the reader takes and returns, the act's fields, the approval key, the box's launch-line builder, the scope records the kernel exposes, and the lupin INI key that chooses the reader. Both builders build against it, so nothing past fakes starts before it is ruled.
2. **Trust-gate rows 1 to 4**: the shared-file edits, the second builder clone, the loader, the persona and task-store project. Without them no trust-gate builder can open.
3. **TG-T2, the act parser in observe**: the first plan, submitted to the cascaded review once TG-T1 is ruled.

## Outstanding actions (not register items)

Named in messages as "trust-gate row N", so they are never mistaken for the kernel's rows.

| # | What | Who | Where the detail is | Needed by | State |
|---|---|---|---|---|---|
| 1 | Carry the six rulings into the shared files: the ruling protocol (Sections 1 and 5a), the kernel builder's loader, the framework's code-location rulings and row 95, one row on the kernel's status page, the chronicle entry | the planning committee | `src/rnd/v0.0.1/handoffs/2026.12.13-the-trust-gate-stream-opens.md` | the first trust-gate session | open |
| 2 | Make the second builder clone: a variant of `src/captures/t19_builder_clone_setup.sh` for `/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder`, and one new line in both clones' checks that fails a commit touching anything outside the clone's write path | the planning committee writes the script; Rick runs it | the handoff, item 7 | the trust-gate builder's first session | open |
| 3 | Rule the builder's loader into force | the planning committee, then Rick | `src/rnd/v0.0.1/04-trust-gate-builder-loader.md` (a draft) | the trust-gate builder's first session | open |
| 4 | Name the trust-gate builder's persona and create the task-store project `unified-headless-wrapper-trust-gate` | Rick | TG-D3 | the trust-gate builder's first session | open |
| 5 | Once TG-T1 is ruled, raise the kernel builder's three call-site tasks as kernel rows: `gate_reader.py` at `list_judged_parts`, the launch wrap in `launch.py`, the scope export | the planning committee | TG-D4; `01-design.md`, Section 2 | TG-T2's observe stage | waits on TG-T1 |
| 6 | File a lupin ticket for approval tickets as an ask category of the prediction engine | Rick | the revised recommendations, Problem 3 | TG-T5; it waits on the kernel's ticket store | open |
