"""
The path grammar: find which of an act's words are paths.

It follows the stage-1 plan, Section B, its rows on path words. It returns path words with their positions, and the
reader resolves them against the act's folder. A word that is None is never a path word. It still keeps its place,
so a later word keeps its own role.
"""
import os
import re
from dataclasses import dataclass

from uhw_trust_gate.prefix_grammar import walk_options
from uhw_trust_gate.reader_tables import (
    FIND_OWN, FIND_RUNNERS, FIND_VALUED, GIT_FLAGS, GIT_VALUED, OPTION_GRAMMARS, PATTERN_FIRST, TEST_BINARY,
    TEST_OTHER_UNARY, TEST_PROGRAMS, TEST_UNARY, TEXT_ONLY, OptionGrammar,
)

SHELL_NAME_VALUE = re.compile( r"([A-Za-z_][A-Za-z0-9_]*)=(.+)", re.DOTALL )
NO_OPTIONS       = OptionGrammar( source="the stage-1 plan, B6: any other program, read by the last rule" )
TEST_CONNECTIVES = { "-a", "-o", "&&", "||" }
TEST_OPENERS     = { "!", "(" }
FIND_EXPRESSION  = { "(", "!", ")" }
FIND_ENDS        = { ";", "+" }


@dataclass( frozen=True )
class PathWord:
    """
    One path word: its index in the act's words, and the text that is the path.

    `expands_home` is true only for the value side of `NAME=value`, whose leading `~` bash expands. The reader has
    already expanded a whole word. A `--name=~/…` value is left as written.
    """
    index        : int
    text         : str
    expands_home : bool = False


@dataclass( frozen=True )
class PathWords:
    """The path words of one act, and the three fields of its own."""
    words         : tuple = ()
    base          : str   = None
    base_unknown  : bool  = False
    implied_start : str   = None

    @property
    def indexes( self ):
        """Return the indexes of the path words, in order."""
        return tuple( word.index for word in self.words )


def read_operand( words, index ):
    """
    Return the PathWord an operand gives, or None when it gives none.

    Requires:
        - index is an index into words

    Ensures:
        - None, the empty word and `-` give none
        - a word `NAME=value` whose name is a shell name gives its value side; its leading `~` expands, as in bash
        - any other word gives itself

    Raises:
        - nothing
    """
    word = words[ index ]
    if word is None or word in ( "", "-" ): return None
    match = SHELL_NAME_VALUE.fullmatch( word )
    if match: return PathWord( index, match.group( 2 ), expands_home=True )
    return PathWord( index, word )


def read_option_paths( option, grammar ):
    """
    Return the PathWords an option's values give.

    Requires:
        - option is an OptionWord read by walk_options with grammar

    Ensures:
        - an option the grammar names gives its values as paths only when it is path-valued
        - a long option the grammar does not name gives the value side of `--name=value`, which is left as written
        - a value that is None gives none

    Raises:
        - nothing
    """
    named = option.option in grammar.valued or option.option in grammar.twice_valued or option.option in grammar.flags
    if named and option.option not in grammar.path_valued: return ()
    if not named and not ( option.option.startswith( "--" ) and option.values ): return ()
    found = []
    for position, value in enumerate( option.values ):
        if value is None or value == "": continue
        index = option.value_indexes[ position ] if option.value_indexes else option.index
        found.append( PathWord( index, value ) )
    return tuple( found )


def read_by_options( words, program_index, program ):
    """
    Return the PathWords of a program, read by its option grammar or by the last rule.

    Requires:
        - program is the base name of words[ program_index ]

    Ensures:
        - every operand is a path word, by the rule of `read_operand`, except the first operand of a pattern program
          when no pattern option is given; that first operand counts by its place even when it is None
        - the values of valued options are never paths, unless the option is path-valued

    Raises:
        - nothing
    """
    grammar  = OPTION_GRAMMARS.get( program, NO_OPTIONS )
    walk     = walk_options( words, grammar, program_index + 1 )
    operands = list( walk.operands )
    if program in PATTERN_FIRST and not any( option.option in grammar.pattern_options for option in walk.options ): operands = operands[ 1: ]
    found = [ word for word in ( read_operand( words, index ) for index in operands ) if word is not None ]
    for option in walk.options: found.extend( read_option_paths( option, grammar ) )
    return PathWords( tuple( sorted( found, key=lambda word: word.index ) ) )


def read_git( words, program_index ):
    """
    Return the PathWords of git: the values of `-C`, and the words after `--`.

    Requires:
        - words[ program_index ] names git

    Ensures:
        - git's own options before its verb are skipped by GIT_VALUED and GIT_FLAGS
        - base is the folder the `-C` options name, joined in order, or None with no `-C`
        - base_unknown when a `-C` value is None; then only absolute words after `--` are path words
        - a message, a branch and a revision are never path words

    Raises:
        - nothing
    """
    at, base, base_unknown, found = program_index + 1, None, False, []
    while at < len( words ) and words[ at ] is not None and words[ at ].startswith( "-" ) and words[ at ] != "--":
        name = words[ at ].split( "=", 1 )[ 0 ]
        if name == "-C":
            value = words[ at + 1 ] if at + 1 < len( words ) else None
            if value is None: base, base_unknown = None, True
            elif not base_unknown:
                base = value if base is None else os.path.join( base, value )
                found.append( PathWord( at + 1, base ) )
            at += 2
        elif words[ at ] in GIT_VALUED: at += 2
        else:                            at += 1
    if "--" in words[ program_index + 1: ]:
        start = words.index( "--", program_index + 1 ) + 1
        for index in range( start, len( words ) ):
            word = read_operand( words, index )
            if word is not None and ( not base_unknown or word.text.startswith( "/" ) ): found.append( word )
    return PathWords( tuple( found ), base, base_unknown )


def read_find( words, program_index ):
    """
    Return the PathWords of find: its starting points.

    Requires:
        - words[ program_index ] names find

    Ensures:
        - `-H`, `-L`, `-P`, `-D <debug>` and `-O<level>` are skipped
        - the starting points are the operands before the first expression word; nothing after is a path word
        - a starting point that is None counts as one and is no path word
        - with no starting point, implied_start is `.`

    Raises:
        - nothing
    """
    at = program_index + 1
    while at < len( words ) and words[ at ] is not None:
        if words[ at ] in FIND_OWN or re.fullmatch( r"-O[0-9]*", words[ at ] ): at += 1
        elif words[ at ] in FIND_VALUED:                                         at += 2
        else:                                                                    break
    found, starts = [], 0
    while at < len( words ):
        word = words[ at ]
        if word is not None and ( word.startswith( "-" ) and word != "-" or word in FIND_EXPRESSION ): break
        starts += 1
        if word is not None: found.append( PathWord( at, word ) )
        at += 1
    return PathWords( tuple( found ), implied_start=None if starts else "." )


def list_find_runs( words, program_index ):
    """
    Return the spans of the acts find's runners begin, as ( first word, end ) pairs.

    Requires:
        - words[ program_index ] names find

    Ensures:
        - each runner in FIND_RUNNERS begins a nested act at the next word; the end is exclusive, a `;` or a `+`, or the end
          of the words

    Raises:
        - nothing
    """
    runs, at = [], program_index + 1
    while at < len( words ):
        if words[ at ] in FIND_RUNNERS:
            end = at + 1
            while end < len( words ) and words[ end ] not in FIND_ENDS: end += 1
            runs.append( ( at + 1, end ) )
            at = end
        at += 1
    return tuple( runs )


def read_test( words, program_index ):
    """
    Return the PathWords of `[`, `[[` and `test`.

    Requires:
        - words[ program_index ] names one of the three

    Ensures:
        - the closing `]` or `]]` is dropped
        - the operand of a unary file-test operator is a path word; `-a` is one only in unary position
        - both operands of `-nt`, `-ot` and `-ef` are path words
        - patterns, strings and the operands of the other operators are not

    Raises:
        - nothing
    """
    end = len( words )
    if words[ program_index ] in ( "[", "[[" ) and end > program_index + 1 and words[ -1 ] in ( "]", "]]" ): end -= 1
    found, at, expecting = [], program_index + 1, True
    while at < end:
        word = words[ at ]
        if not expecting:
            if word in TEST_CONNECTIVES: expecting = True
            at += 1
            continue
        if word in TEST_OPENERS:
            at += 1
            continue
        if word in TEST_UNARY and at + 1 < end:
            operand = read_operand( words, at + 1 )
            if operand is not None: found.append( operand )
            at, expecting = at + 2, False
            continue
        if word in TEST_OTHER_UNARY and at + 1 < end:
            at, expecting = at + 2, False
            continue
        operator = words[ at + 1 ] if at + 1 < end else None
        if operator in TEST_BINARY and at + 2 < end:
            found.extend( word for word in ( read_operand( words, at ), read_operand( words, at + 2 ) ) if word is not None )
            at, expecting = at + 3, False
            continue
        at, expecting = ( at + 3 if operator is not None and operator not in TEST_CONNECTIVES and at + 2 < end else at + 1 ), False
    return PathWords( tuple( found ) )


def read_path_words( words, program_index ):
    """
    Return the PathWords of an act.

    Requires:
        - words is a list of strings or None; program_index is the index of the program's word

    Ensures:
        - a program word that is None gives no path word
        - `echo` and `printf` give none; git, find and the three test programs are read by their own rules
        - `head`, `tail` and the pattern programs are read by their option grammars
        - any other program, the table naming it or not, gives every word that is not an option, and the value side of
          `--name=value` and `NAME=value`

    Raises:
        - nothing
    """
    word = words[ program_index ]
    if word is None: return PathWords()
    program = os.path.basename( word ) if word not in TEST_PROGRAMS else word
    if program in TEXT_ONLY:     return PathWords()
    if program == "git":         return read_git( words, program_index )
    if program == "find":        return read_find( words, program_index )
    if program in TEST_PROGRAMS: return read_test( words, program_index )
    return read_by_options( words, program_index, program )
