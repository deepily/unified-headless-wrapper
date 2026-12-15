"""
The prefix grammar: find the program a chain of prefix words runs.

It follows the stage-1 plan, Section B, its rows on prefix words. A word is a string, or None for a word unknown
until run time. Nothing here parses a line: the reader hands in words. One walker, `walk_options`, reads options
strictly for a prefix word, where an unknown option makes the act opaque. It reads them leniently for a program in
the option table, whose options never make an act opaque.
"""
import os
import re
from dataclasses import dataclass

from uhw_trust_gate.reader_tables import PREFIX_GRAMMARS, PREFIX_OPTION, PREFIX_UNKNOWN, OptionGrammar, PrefixGrammar

ASSIGNMENT = re.compile( r"[A-Za-z_][A-Za-z0-9_]*=" )
NUMBER     = re.compile( r"-[0-9]+" )


@dataclass( frozen=True )
class OptionWord:
    """One option the walker read: its word, its name, its values and where they came from."""
    index         : int
    option        : str
    values        : tuple = ()
    value_indexes : tuple = ()


@dataclass( frozen=True )
class OptionWalk:
    """What `walk_options` read: options, operands, where it stopped, and why."""
    options      : tuple
    operands     : tuple
    stop         : int
    unknown      : str  = ""
    runs_nothing : bool = False


@dataclass( frozen=True )
class PrefixReading:
    """What a chain of prefix words says about the act it starts."""
    program_index  : int  = None
    reason         : str  = ""
    folder         : str  = None
    folder_unknown : bool = False
    unknown_tail   : bool = False
    replacement    : str  = None


def take_values( words, at, count ):
    """
    Return ( values, value_indexes ) for an option at `at` that takes `count` following words.

    Requires:
        - words is a list of strings or None; at is an index into words; count is 1 or 2

    Ensures:
        - takes at most `count` words after `at`, fewer when the words end
        - a value that is None stays None: it is unknown, and still consumed

    Raises:
        - nothing
    """
    indexes = tuple( range( at + 1, min( at + 1 + count, len( words ) ) ) )
    return tuple( words[ index ] for index in indexes ), indexes


def read_long_option( words, at, grammar ):
    """
    Return ( OptionWord, unknown ) for a word beginning `--`, read by a grammar.

    Requires:
        - words[ at ] is a string beginning with `--` and longer than two characters
        - grammar is a PrefixGrammar or an OptionGrammar

    Ensures:
        - a valued option takes its joined value, or else the next word
        - a joined-only option takes its joined value, or else the grammar's default value, and never the next word
        - a flag given a joined value, or an option the grammar does not name, is returned as `unknown`

    Raises:
        - nothing
    """
    word                  = words[ at ]
    name, equals, joined  = word.partition( "=" )
    twice                 = grammar.twice_valued if isinstance( grammar, OptionGrammar ) else {}
    joined_only           = grammar.joined_only if isinstance( grammar, PrefixGrammar ) else {}
    if name in grammar.valued:
        if equals: return OptionWord( at, name, ( joined, ) ), ""
        values, indexes = take_values( words, at, 1 )
        return OptionWord( at, name, values, indexes ), ""
    if name in twice and not equals:
        values, indexes = take_values( words, at, 2 )
        return OptionWord( at, name, values, indexes ), ""
    if name in joined_only: return OptionWord( at, name, ( joined if equals else grammar.default_value, ) ), ""
    if name in grammar.flags and not equals: return OptionWord( at, name ), ""
    return OptionWord( at, name, ( joined, ) if equals else () ), word


def read_short_options( words, at, grammar, strict ):
    """
    Return ( OptionWords, unknown ) for a word of short options, read letter by letter.

    Requires:
        - words[ at ] is a string beginning with one `-` and longer than one character

    Ensures:
        - a letter that takes none is read and the next letter taken
        - the first letter that takes a value takes the rest of the word, or the next word when nothing is left
        - a joined-only letter takes the rest of the word, or the grammar's default value, never the next word
        - a letter the grammar does not hold: strict, the whole word is returned as `unknown`; lenient, it is read as
          an option that takes none

    Raises:
        - nothing
    """
    word, letters, found = words[ at ], words[ at ][ 1: ], []
    joined_only          = grammar.joined_only if isinstance( grammar, PrefixGrammar ) else {}
    for position, letter in enumerate( letters ):
        option, rest = "-" + letter, letters[ position + 1: ]
        if option in grammar.valued:
            if rest: found.append( OptionWord( at, option, ( rest, ) ) )
            else:
                values, indexes = take_values( words, at, 1 )
                found.append( OptionWord( at, option, values, indexes ) )
            return tuple( found ), ""
        if option in joined_only:
            found.append( OptionWord( at, option, ( rest or grammar.default_value, ) ) )
            return tuple( found ), ""
        if option in grammar.flags or not strict:
            found.append( OptionWord( at, option ) )
            continue
        return tuple( found ), word
    return tuple( found ), ""


def walk_options( words, grammar, start ):
    """
    Read the options of a prefix word or of a program, from `start`.

    Requires:
        - words is a list of strings or None; 0 <= start <= len( words )
        - grammar is a PrefixGrammar (a strict walk) or an OptionGrammar (a lenient walk)

    Ensures:
        - reads `--name=value`, a value joined to a short option, clusters of short options, `-<number>` where the
          grammar allows it, `--`, and, where the grammar skips them, `NAME=value` words
        - strict: stops at the first word that is not an option (the program, or a leading word), at a word that is
          None, or after `--`; an option the grammar does not know stops the walk with `unknown` set; an option with
          which the prefix runs nothing stops it with `runs_nothing` set
        - lenient: reads every word; a word that is not an option, a word that is None in an option's place, and every
          word after `--` is an operand, by its index
        - the words an option's value came from are never operands

    Raises:
        - nothing
    """
    strict   = isinstance( grammar, PrefixGrammar )
    options  = []
    operands = []
    at       = start
    ended    = False
    while at < len( words ):
        word = words[ at ]
        if ended or word is None or word == "-" and "-" not in grammar.flags or not word.startswith( "-" ):
            if strict and not ( word is not None and grammar.skips_assignments and ASSIGNMENT.match( word ) and not ended ):
                return OptionWalk( tuple( options ), (), at )
            if not strict: operands.append( at )
            at += 1
            continue
        if word == "--":
            ended = True
            at   += 1
            if strict: return OptionWalk( tuple( options ), (), at )
            continue
        if strict and word in grammar.runs_nothing:
            return OptionWalk( tuple( options ) + ( OptionWord( at, word ), ), (), at, runs_nothing=True )
        if word == "-" or strict and grammar.number_option and NUMBER.fullmatch( word ):
            options.append( OptionWord( at, word ) )
            at += 1
            continue
        if word.startswith( "--" ):
            found, unknown = read_long_option( words, at, grammar )
            found          = ( found, )
        else:
            found, unknown = read_short_options( words, at, grammar, strict )
        if unknown and strict: return OptionWalk( tuple( options ), (), at, unknown=unknown )
        options.extend( found )
        consumed = [ index for option in found for index in option.value_indexes ]
        at       = max( consumed ) + 1 if consumed else at + 1
    return OptionWalk( tuple( options ), tuple( operands ), at )


def join_folder( folder, value ):
    """
    Return the folder a folder option leaves, after the one an earlier prefix set.

    Requires:
        - value is a string

    Ensures:
        - an absolute value replaces the folder; a relative one is joined to it, or stands alone when none was set

    Raises:
        - nothing
    """
    return value if folder is None else os.path.join( folder, value )


def read_prefixes( words ):
    """
    Return the PrefixReading of an act's words: the program its prefix words run.

    Requires:
        - words is a non-empty list of strings or None, the act's words in order

    Ensures:
        - a first word that is no prefix is the program: program_index 0, nothing else set
        - each prefix word is read by its own grammar; prefixes nest; the program is the first word none consumes
        - a value of a prefix's option is never the program
        - an option a prefix does not know gives the reason PREFIX_OPTION and no program
        - a program word that is None gives the reason PREFIX_UNKNOWN, for the last prefix, and no program
        - a prefix with nothing after it, or given an option with which it runs nothing, is itself the program
        - folder: the folder the prefixes set, or None; folder_unknown when one is set to a value unknown until run
          time, and then the act is not opaque
        - unknown_tail when an `xargs` stands in the chain; replacement: the text `xargs` replaces, or None

    Raises:
        - nothing
    """
    index, folder, folder_unknown, unknown_tail, replacement = 0, None, False, False, None
    while True:
        word    = words[ index ]
        name    = None if word is None else os.path.basename( word )
        grammar = PREFIX_GRAMMARS.get( name )
        if grammar is None:
            return PrefixReading( index, "", folder, folder_unknown, unknown_tail, replacement )
        walk = walk_options( words, grammar, index + 1 )
        if walk.unknown:
            return PrefixReading( None, PREFIX_OPTION.format( prefix=name, option=walk.unknown ), folder, folder_unknown, unknown_tail, replacement )
        if walk.runs_nothing:
            return PrefixReading( index, "", folder, folder_unknown, unknown_tail, replacement )
        for option in walk.options:
            value = option.values[ 0 ] if option.values else None
            if option.option in grammar.folder_options:
                if value is None:                folder, folder_unknown = None, True
                elif value.startswith( "/" ):    folder, folder_unknown = value, False
                elif not folder_unknown:         folder = join_folder( folder, value )
            if option.option in grammar.replacement_options: replacement = value
        at = walk.stop + grammar.leading_words
        if at >= len( words ):
            return PrefixReading( index, "", folder, folder_unknown, unknown_tail, replacement )
        if words[ at ] is None:
            return PrefixReading( None, PREFIX_UNKNOWN.format( prefix=name ), folder, folder_unknown, unknown_tail, replacement )
        unknown_tail = unknown_tail or grammar.unknown_tail
        index        = at


def mark_run_time_words( words, reading ):
    """
    Return the act's words, with those `xargs` fills at run time made unknown.

    Requires:
        - reading is the PrefixReading of words, with a program

    Ensures:
        - the result keeps every index of words
        - after the program, a word containing the replacement text is None
        - with unknown_tail, one None is added at the end: the word `xargs` appends

    Raises:
        - nothing
    """
    marked = list( words )
    if reading.replacement:
        for index in range( reading.program_index + 1, len( marked ) ):
            if marked[ index ] is not None and reading.replacement in marked[ index ]: marked[ index ] = None
    if reading.unknown_tail: marked.append( None )
    return marked
