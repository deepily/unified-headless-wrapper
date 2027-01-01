# Reuse records of the older functions of `engines.jetski_family`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `engines.jetski_family.build_transcript_path`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_transcript_path :: rs-3cd54462c6 :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.get_kernel_directory :: RELATED :: path builders for other folders under a home
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_transcript_path :: rs-3cd54462c6 :: unified-headless-wrapper-builder:uhw_kernel.archive_sweep.get_archive_directory :: RELATED :: path builders for other folders under a home
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_transcript_path :: rs-3cd54462c6 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not build a transcript's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_transcript_path :: rs-3cd54462c6 :: unified-headless-wrapper-builder:uhw_kernel.builtin_tools.compare_vetting_reply :: UNRELATED :: does not build a transcript's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_transcript_path :: rs-3cd54462c6 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_opening_frame :: UNRELATED :: does not build a transcript's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_transcript_path :: rs-3cd54462c6 :: unified-headless-wrapper-builder:uhw_kernel.gate.build_record :: UNRELATED :: does not build a transcript's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_transcript_path :: rs-3cd54462c6 :: unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_conversation_not_found :: UNRELATED :: does not build a transcript's path
RULING unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.build_transcript_path :: DISTINCT it builds the engine's transcript path from its own folder parts, which no other path builder does :: reuse-receipt: 9b797765560b3781 :: search: rs-3cd54462c6
REUSE-OUTCOME 9b797765560b3781 :: rs-3cd54462c6 :: WROTE_NEW joins home, TOKEN_FOLDER and the transcript parts filled with the conversation id :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `engines.jetski_family.is_conversation_not_found`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_conversation_not_found :: rs-667ae93db0 :: unified-headless-wrapper-builder:uhw_kernel.launch_outcome.read_engine_sentence :: RELATED :: extracts a sentence from the same inputs, without testing for this one
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_conversation_not_found :: rs-667ae93db0 :: unified-headless-wrapper-builder:uhw_kernel.engine_account.classify_error :: RELATED :: classifies quota and auth errors, not a missing conversation
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_conversation_not_found :: rs-667ae93db0 :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not recognize a missing conversation
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_conversation_not_found :: rs-667ae93db0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.decide_failed_launch :: RELATED :: the caller side of a failed launch
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_conversation_not_found :: rs-667ae93db0 :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.begin_respin :: UNRELATED :: does not recognize a missing conversation
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_conversation_not_found :: rs-667ae93db0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.launch :: UNRELATED :: does not recognize a missing conversation
SEARCHED unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_conversation_not_found :: rs-667ae93db0 :: unified-headless-wrapper-builder:uhw_kernel.session.Session.handle_opening_frame :: UNRELATED :: does not recognize a missing conversation
RULING unified-headless-wrapper-builder:uhw_kernel.engines.jetski_family.is_conversation_not_found :: DISTINCT it recognizes the engine's own missing-conversation sentence in a refused launch, which no other classifier does :: reuse-receipt: d17bed1a1ba2dfc4 :: search: rs-667ae93db0
REUSE-OUTCOME d17bed1a1ba2dfc4 :: rs-667ae93db0 :: WROTE_NEW looks for the formatted sentence in the result error and stderr lines :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
