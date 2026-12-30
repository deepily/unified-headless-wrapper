---
capability: uhw-kernel-manager-advice-vetting
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_undelivered_advice@3f7c20bed8
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_advice@b33a25f170
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_refused_card_body@80c5d312fc
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_advice@835f630fdd
  - unified-headless-wrapper-builder:uhw_kernel.manager_advice.build_vetting_unfinished_card_body@3ca5e4e776
---
# Advice about vetting and undelivered messages

These `uhw_kernel.manager_advice` functions word what the manager and the human are told when an engine's vetting or a delivery fails. The other lines are on [[uhw-kernel-manager-advice]].

- Vetting: `build_vetting_refused_advice` and `build_vetting_unfinished_advice` tell a new persona's manager that its engine did not pass vetting or that the vetting could not finish. `build_vetting_refused_card_body` and `build_vetting_unfinished_card_body` word the human's cards for a refused version and an unfinished forced run. The unfinished card names the cause and, when the trial gave one, the sentence that ended it in parentheses after it.
- `build_undelivered_advice` tells of a message that could not be delivered after the route answered, naming the error's class.
