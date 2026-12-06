"""
Count spoken sentences in a reply for voice.result's spoken_sentences field.

A sentence is a unit that carries a claim, while structural elements count nothing.
Tables, code spans, headings, horizontal rules, and pointer-only lines are ignored.
Bullets and quotes with prose count, and a prose line without terminal punctuation counts as one.
Abbreviations, decimals, versions, file names, and ellipses are masked before counting.
This module uses only the Python standard library.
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
    Replace non-sentence-ending periods with the mask character.

    Requires:
        - text is a string

    Ensures:
        - returns a string of the same length as text
        - replaces periods in abbreviations, decimals, versions, file names and ellipses with the mask character

    Raises:
        - nothing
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
