---
capability: uhw-kernel-sentences
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.sentences.mask_full_stops@953efe7230
  - unified-headless-wrapper-builder:uhw_kernel.sentences.find_prose_lines@25e6766d59
  - unified-headless-wrapper-builder:uhw_kernel.sentences.count_sentences@86ffe3fcf6
---
# Counting spoken sentences

`uhw_kernel.sentences` counts the sentences of a reply that carry a claim. It uses only the standard library.

- `mask_full_stops` replaces the full stops of abbreviations, decimals, versions, listed file extensions and ellipses with a space, so the length is unchanged.
- `find_prose_lines` removes fenced and inline code, then drops empty lines, table rows and rules, headings, horizontal rules and pointer lines. It returns the other lines, trimmed, without their bullet or quote marker.
- `count_sentences` adds up the sentence ends of each prose line, counting at least one for a line. Text with no prose line counts 0.
