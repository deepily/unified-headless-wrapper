# Trust gate · stage batch · stage 2 (the rules that read acts)

**As of:** 2026-12-14 · **Open.** Details set without a click, each screened by the trust gate's protected list (which trust-gate details keep their own click, TG-Decision-6). Put to Rick as one page and one question before the plan of the second stage goes to the cascaded review: accept all, or name the rows to put individually.

| # | Detail | Set in | Why | Source |
|---|---|---|---|---|
| 1 | The function is named `match_acts`; its inputs are named `acts` and `bounds` | the rules' seam's spec, Sections 2 and 11; the contract file | a verb that says what it does without saying it decides; the contract's own words for its inputs | planning, TG-Decision-9 |
| 2 | The record is named `RuleMatch`; its fields are `rule`, `mode`, `text`, `key` | the same | the kernel's own words for a rule's parts | planning, TG-Decision-9 |
| 3 | The act's seventh field is named `folder`, and is `None` when not known | the spec, Section 5; the contract file | the contract already calls the reader's input `folder` | planning, TG-Decision-9 |
| 4 | A rule matches once for a line, on its first matching act | the spec, Section 2 | the kernel's rules do the same: the first part that matches gives the reason | planning, TG-Decision-9 |
| 5 | `key` is `None` for an enforce or an observe match | the spec, Section 2 | only an ask opens a ticket | planning, TG-Decision-9 |
| 6 | A folder the reader cannot name is written `an unknown folder` in the history rule's key | the spec, Section 5 | the key's words are what the approver reads in the question | planning, TG-Decision-9 |
| 7 | The reasons put into the failure text: the error's type and message; `they did not answer in time`; `they returned something that is not a list of matches` | the spec's reference, `call_rules` | the ruled text has a place for a reason and names none | planning, TG-Decision-9 |
| 8 | The time bound of `match_acts` is the builder's to propose, as the reader's was | the spec, Section 6 | measured on the host, not guessed | planning, TG-Decision-9 |
| 9 | The acceptance family is `TG-Rules-1` to `TG-Rules-8` | the spec, Section 13 | `TG-Parser-` is the act parser's | planning, TG-Decision-9 |
| 10 | The two later stages are named "the rules that ask" and "the file rule" | the spec, Section 9; the register | names for what the ruling placed | planning, TG-Decision-9 |
