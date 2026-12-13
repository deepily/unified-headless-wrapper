---
capability: uhw-kernel-sentences
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.sentences.mask_full_stops@ae8388e317
  - unified-headless-wrapper-builder:uhw_kernel.sentences.find_prose_lines@9e8c422edd
  - unified-headless-wrapper-builder:uhw_kernel.sentences.count_sentences@29d84755ca
---
# Counting spoken sentences

`uhw_kernel.sentences` counts the sentences of a reply that carry a claim. It uses only the standard library.

- `mask_full_stops` replaces the full stops of abbreviations, decimals, versions, listed file extensions and ellipses with a space, so the length is unchanged.
- `find_prose_lines` removes fenced and inline code, then drops empty lines, table rows and rules, headings, horizontal rules and pointer lines. It returns the other lines, trimmed, without their bullet or quote marker.
- `count_sentences` adds up the sentence ends of each prose line, counting at least one for a line. Text with no prose line counts 0.
