---
capability: uhw-kernel-reply-pyramid
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.strip_spoken_syntax@df68fcc075
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.has_spoken_markup@a059faba2f
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.find_first_sentence@dc0f64f03c
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.read_markers@581eb74ee5
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.parse_pyramid@45bfe09224
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.build_document_slug@a45dc8855d
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.build_document_name@8f48aa37f7
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.build_link_line@dee1cd0da6
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.find_free_name@921b800d03
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.write_document@a52b78e24b
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.cut_abstract_head@918a6cd7b8
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.finalize_pyramid@2f5366491d
  - unified-headless-wrapper-builder:uhw_kernel.redaction.redact@6aff894846
---
# Reply pyramid: spoken, abstract and document

`uhw_kernel.pyramid` splits a persona's final message into spoken, abstract and document sections. `uhw_kernel.redaction` hides secrets first. The post is on [[uhw-kernel-reply-posting]].

- `parse_pyramid` reads the marker lines `<<<abstract` and `<<<document` and returns a `ResponsePyramid` with repair details. It repairs a reply mechanically, without a model.
- `read_markers` lists the markers and counts unknown lines that start with `<<<`. A reply may hold at most three spoken lines.
- `strip_spoken_syntax` removes list, heading, emphasis, code and link syntax from a line. `has_spoken_markup` reports whether any remains.
- `find_first_sentence` returns the first sentence of the first line that has words.
- `build_document_slug`, `build_document_name` and `find_free_name` name a document file `yyyy.mm.dd-<persona>-<slug>.md` and never reuse a name.
- `write_document` writes redacted content atomically to the transient or the persistent folder. `build_link_line` makes the `Open:` link the abstract carries.
- `cut_abstract_head` cuts a long abstract at a blank line, else at a word boundary. `finalize_pyramid` redacts, spills long abstracts to a document and writes any document.
- `redact` replaces each secret pattern with `<redacted:kind:hash>`, using an eight-character SHA-256 prefix.
