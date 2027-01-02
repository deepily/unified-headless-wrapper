# Reuse records of the older functions of `gate_settlement`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `gate_settlement.build_settle_gate`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_gate_wiring :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.note_unknown :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: RELATED :: the re-spin it starts
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.vetting.change_entry :: RELATED :: Writes the vetted entry this calls it for.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_unknown_tool_record :: RELATED :: parts it calls
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.post_alert_of :: UNRELATED :: Builds a poster of high alerts.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.card_poster.CardPoster.post_card :: UNRELATED :: does not settle a gate decision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.is_known_to_gate :: UNRELATED :: does not settle a gate decision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.release_waiting_respin :: UNRELATED :: does not settle a gate decision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not settle a gate decision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.gate_reader.list_contract_differences :: UNRELATED :: does not settle a gate decision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_rules :: UNRELATED :: does not settle a gate decision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_contract :: UNRELATED :: does not settle a gate decision
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: rs-94d102e3a5 :: unified-headless-wrapper-builder:uhw_kernel.api.find_removed_contract_items :: UNRELATED :: does not settle a gate decision
RULING unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: DISTINCT it builds the after-decision effects, a re-spin once for a contract refusal and one note for an unknown tool, which no other function does :: reuse-receipt: b3a95e6740fd16ac :: search: rs-94d102e3a5
REUSE-OUTCOME b3a95e6740fd16ac :: rs-94d102e3a5 :: WROTE_NEW returns the settle_gate coroutine :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `gate_settlement.build_unknown_tool_card`

Repeated by the author (Tiberius) after the tidy of the repeated functions, worktree on `361b134`. Rulings rest on the source.

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.match_unknown_tool :: UNRELATED :: does not word the notice of an unknown tool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_human_card :: RELATED :: it calls this for the card's priority and type
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_refusal_text :: UNRELATED :: does not word the notice of an unknown tool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_settle_gate :: RELATED :: its caller
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.gate_rules.build_unknown_tool_reason :: RELATED :: words the refusal the persona reads, not the human's notice
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.build_unknown_tool_record :: RELATED :: builds the log record of the same refusal
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.find_unknown :: UNRELATED :: does not word the notice of an unknown tool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.note_unknown :: UNRELATED :: does not word the notice of an unknown tool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.gate.Decision :: UNRELATED :: does not word the notice of an unknown tool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.card_post.build_card_query :: UNRELATED :: does not word the notice of an unknown tool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.build_message_from_frame :: UNRELATED :: does not word the notice of an unknown tool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: does not word the notice of an unknown tool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.notifications.build_reply_poster :: UNRELATED :: does not word the notice of an unknown tool
SEARCHED unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: rs-97f6e04398 :: unified-headless-wrapper-builder:uhw_kernel.engine_account_host.AccountMonitor.build_lapse_card :: UNRELATED :: does not word the notice of an unknown tool
RULING unified-headless-wrapper-builder:uhw_kernel.gate_settlement.build_unknown_tool_card :: DISTINCT it words the notice of an unknown tool's first refusal, and builds the card with build_human_card :: reuse-receipt: ef25fdef50270122 :: search: rs-97f6e04398
REUSE-OUTCOME ef25fdef50270122 :: rs-97f6e04398 :: WROTE_NEW words the notice and hands it to build_human_card :: 52f760d1-d23f-488c-adfb-fad4efe30895#diff
```
