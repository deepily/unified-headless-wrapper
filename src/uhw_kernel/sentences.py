"""
sentences.py: the count of a reply's spoken sentences, `voice.result`'s `spoken_sentences` (voice-out spec, Section 7).

A port, with no import from lupin (D45), of the DM tutor's counter (lupin `src/cosa/agents/dm_tutor/sentences.py`,
`count_sentences` and the rule it stands on). One rule decides every case:

    A sentence is a unit that carries a claim. Anything that asserts nothing is structure, and is not counted.

So a table row, a fenced or inline code span, a heading, a horizontal rule and a line that is nothing but a pointer (a path,
a link, an address, a bare row id) count nothing; a bullet with prose counts; a prose line with no full stop counts as one.
Periods that end no sentence (abbreviations, decimals, versions, a file name, an ellipsis) are masked before counting.

Not ported, because they belong to the DM path and no reply carries them: the tutor's canned postscript and its "condensed in
transit" notice, which the reference counts as structure; and the pointer restore of a rewrite. Standard library only.
"""

import re

ABBREVIATIONS = [
    "e.g.", "i.e.", "etc.", "vs.", "cf.", "approx.", "al.",
    "Dr.", "Mr.", "Mrs.", "Ms.", "Prof.", "St.", "Jr.", "Sr.",
    "Fig.", "No.", "p.", "pp.", "Sec.", "Ch.",
]
MASK = " "                       # a space: the same length, and never a full stop

FENCE           = re.compile( r"```.*?```", re.DOTALL )
INLINE_CODE     = re.compile( r"`[^`\n]+`" )
TABLE_ROW       = re.compile( r"^\s*\|.*\|\s*$" )
TABLE_RULE      = re.compile( r"^\s*\|?[\s:*-]*[-]{2,}[\s:|*-]*$" )
HEADING         = re.compile( r"^\s*#{1,6}\s" )
HORIZONTAL_RULE = re.compile( r"^\s*([-*_]\s*){3,}$" )
BULLET          = re.compile( r"^\s*(?:[-*+•]|\d+[.)])\s+" )
QUOTE           = re.compile( r"^\s*>\s?" )

CODE_EXTENSIONS     = r"py|md|ini|sh|json|ya?ml|txt|js|jsx|ts|tsx|html|css|sql|toml|cfg|xml"
BARE_ROW_IDENTIFIER = r"(?=[0-9a-f]*[a-f])[0-9a-f]{8}"          # at least one hex letter, so "20260821" is a number
POINTER_TOKEN       = (
    r"(?:[A-Za-z][A-Za-z0-9+.-]*://[^\s)]+"                     # an address: https://, file://
    r"|~?/?(?:[\w.@%+-]+/)+[\w.@%+#?=&-]*(?::\d+)?"             # a slashed path, with an optional :line
    rf"|\b[\w-]+\.(?:{CODE_EXTENSIONS})\b(?::\d+)?"             # a bare file name with its extension, with an optional :line
    rf"|\b{BARE_ROW_IDENTIFIER}\b)"                             # a bare row id of eight hex characters
)
POINTER_LEAD_IN = r"(?:(?:see|details?|detail|path|more|here|full\s+detail)\s*:?\s+|[→↳>]\s*)?"
POINTER_OR_LINK = rf"(?:\[[^\]]*\]\(\s*[^\s)]*/[^\s)]*\s*\)|{POINTER_TOKEN})"
POINTER_LINE    = re.compile( rf"^\s*{POINTER_LEAD_IN}{POINTER_OR_LINK}(?:[,;]?\s+{POINTER_OR_LINK})*[.,;]?\s*$", re.IGNORECASE )

NOT_A_FULL_STOP = re.compile(
    r"\b\d+(?:\.\d+)+\b"                                        # 0.2.0, 3.6, 127.0.0.1
    r"|\bv\d+(?:\.\d+)*\b"                                      # v0.1.7
    r"|\b\w+\.(?:py|md|ini|sh|json|ya?ml|txt|js|ts|html|css|sql|toml|cfg)\b(?::\d+)?"
    r"|\.\.\.|…"                                                # an ellipsis
)
SENTENCE_END = re.compile( r"[.!?]+(?=\s|$)" )


def mask_full_stops( text ):
    """
    Requires:
        - text is a string

    Ensures:
        - returns text of the same length, each period that ends no sentence replaced by MASK: abbreviations, decimals,
          versions, file names and ellipses
    """
    for abbreviation in ABBREVIATIONS:
        text = text.replace( abbreviation, abbreviation.replace( ".", MASK ) )
    return NOT_A_FULL_STOP.sub( lambda match: match.group( 0 ).replace( ".", MASK ), text )


def find_prose_lines( text ):
    """
    Requires:
        - text is a string

    Ensures:
        - returns the lines that carry claims, trimmed, in order: fenced and inline code removed first; empty lines, table rows
          and rules, headings, horizontal rules and pointer lines dropped; a bullet's or a quote's marker removed and its prose kept
    """
    text = FENCE.sub( " ", text )
    text = INLINE_CODE.sub( " ", text )
    kept = []
    for line in text.splitlines():
        if not line.strip():               continue
        if TABLE_RULE.match( line ):       continue
        if TABLE_ROW.match( line ):        continue
        if HEADING.match( line ):          continue
        if HORIZONTAL_RULE.match( line ):  continue
        if POINTER_LINE.match( line ):     continue
        line = QUOTE.sub( "", BULLET.sub( "", line ) )
        if line.strip(): kept.append( line.strip() )
    return kept


def count_sentences( text ):
    """
    Requires:
        - text is a string

    Ensures:
        - returns the number of claim-carrying sentences, a non-negative integer: for each prose line, its sentence ends once
          the false full stops are masked, and at least one; structure counts nothing; 0 for an empty text or one of structure only
    """
    return sum( max( 1, len( SENTENCE_END.findall( mask_full_stops( line ) ) ) ) for line in find_prose_lines( text ) )
