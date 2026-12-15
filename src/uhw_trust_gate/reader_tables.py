"""
All the data the act reader reads: for now, only the eight reasons an act is opaque.

The stage-1 plan has the first phase create this module with the reasons alone, and the second phase add the
grammars. Each reason is copied from the reference reader's constants in the act parser's spec, Section 17
(`src/rnd/v0.0.1/trust-gate/specs/2026.12.14-the-act-parser-spec.md`). Its source is written beside it, so no
wording is typed twice: the corpus's form test and the reader both import it.
"""
import re

# ( wording, source ). A placeholder in braces stands for one word of the line.
OPAQUE_REASONS = (
    ( "the line does not parse as bash",                                        "spec, Section 17: NO_PARSE" ),
    ( "the program is held in a variable or a substitution",                    "spec, Section 17: PROGRAM_UNKNOWN" ),
    ( "the prefix {prefix} runs a program held in a variable or a substitution", "spec, Section 17: PREFIX_UNKNOWN" ),
    ( "the prefix {prefix} is given an option the gate does not know, {option}", "spec, Section 17: PREFIX_OPTION" ),
    ( "a shell is handed text built at run time",                               "spec, Section 17: SHELL_TEXT" ),
    ( "a shell reads its commands from a pipe",                                 "spec, Section 17: SHELL_PIPE" ),
    ( "eval is handed text built at run time",                                  "spec, Section 17: EVAL_TEXT" ),
    ( "{program} runs a program held in a variable or a substitution",          "spec, Section 17: RUN_UNKNOWN" ),
)

PLACEHOLDER = re.compile( r"\{[a-z_]+\}" )


def build_reason_pattern( wording ):
    """
    Return the regular expression that a reason text filling one wording matches.

    Requires:
        - wording is one of the wordings of OPAQUE_REASONS

    Ensures:
        - each placeholder matches exactly one word, a run of characters with no blank in it
        - the rest of the wording matches only itself, from the start of the text to its end

    Raises:
        - nothing
    """
    parts = PLACEHOLDER.split( wording )
    return re.compile( "^" + r"\S+".join( re.escape( part ) for part in parts ) + "$" )


REASON_PATTERNS = tuple( ( wording, build_reason_pattern( wording ) ) for wording, _ in OPAQUE_REASONS )


def find_opaque_reason( text ):
    """
    Return the wording of the opaque reason a text fills, or None when it fills none.

    Requires:
        - text is a string

    Ensures:
        - returns the wording, with its placeholders, of the one reason whose pattern the whole text matches
        - returns None for any other text, the empty text included

    Raises:
        - nothing
    """
    for wording, pattern in REASON_PATTERNS:
        if pattern.match( text ): return wording
    return None
