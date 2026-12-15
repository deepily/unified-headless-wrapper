---
capability: uhw-kernel-reply-pyramid
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.strip_spoken_syntax@e4bdaee3a3
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.has_spoken_markup@15752259da
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.find_first_sentence@519dea5d67
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.read_markers@55ed0c8753
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.parse_pyramid@2ff10fa8d7
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.build_document_slug@dbfc56a771
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.build_document_name@94d3b4c220
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.build_link_line@87c030a1ef
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.find_free_name@232c843fbd
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.write_document@0fcf7c1fef
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.cut_abstract_head@75fc107627
  - unified-headless-wrapper-builder:uhw_kernel.pyramid.finalize_pyramid@afc6ce7203
  - unified-headless-wrapper-builder:uhw_kernel.redaction.redact@609efc5306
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
