# Reuse records of the older functions of `settings_digest`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `settings_digest.build_canonical_text`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: rs-aeeee79cc4 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_settings_text :: RELATED :: Builds the settings text.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: rs-aeeee79cc4 :: unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: UNRELATED :: Redaction, records and digest wrappers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: rs-aeeee79cc4 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: RELATED :: Hashes its result.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: rs-aeeee79cc4 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_settings_digest :: UNRELATED :: Redaction, records and digest wrappers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: rs-aeeee79cc4 :: unified-headless-wrapper-builder:uhw_kernel.redaction.redact :: UNRELATED :: Redaction, records and digest wrappers.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: rs-aeeee79cc4 :: unified-headless-wrapper-builder:uhw_kernel.socket_catch_up.build_socket_record :: UNRELATED :: Redaction, records and digest wrappers.
RULING unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: DISTINCT It is the one canonical JSON text, and no other symbol serialises a value that way. :: reuse-receipt: 909639b9cff9274d :: search: rs-aeeee79cc4
REUSE-OUTCOME 909639b9cff9274d :: rs-aeeee79cc4 :: WROTE_NEW the canonical text of a value :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```

## `settings_digest.compute_canonical_digest`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: rs-78338c68e6 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_canonical_text :: RELATED :: Supplies the text.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: rs-78338c68e6 :: unified-headless-wrapper-builder:uhw_kernel.gate.digest_arguments :: RELATED :: Return this digest for arguments and for settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: rs-78338c68e6 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.build_settings_text :: UNRELATED :: Identifiers, redaction and queries.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: rs-78338c68e6 :: unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_settings_digest :: RELATED :: Return this digest for arguments and for settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: rs-78338c68e6 :: unified-headless-wrapper-builder:uhw_kernel.gate.mint_call_id :: UNRELATED :: Identifiers, redaction and queries.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: rs-78338c68e6 :: unified-headless-wrapper-builder:uhw_kernel.redaction.redact :: UNRELATED :: Identifiers, redaction and queries.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: rs-78338c68e6 :: unified-headless-wrapper-builder:uhw_kernel.reply_post.build_reply_query :: UNRELATED :: Identifiers, redaction and queries.
RULING unified-headless-wrapper-builder:uhw_kernel.settings_digest.compute_canonical_digest :: DISTINCT It hashes the canonical text of a value with SHA-256. :: reuse-receipt: 3497c5e64f1cc542 :: search: rs-78338c68e6
REUSE-OUTCOME 3497c5e64f1cc542 :: rs-78338c68e6 :: WROTE_NEW the canonical digest of a value :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
