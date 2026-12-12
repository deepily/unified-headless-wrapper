"""
Which texts of a command line the tool gate judges as commands (row 343).

It answers one question for every command rule: which texts of a command line are judged as commands.
Text is judged when it is run as a command; text that is only quoted is not judged.
Dependency-free. The rules themselves (what a judged part may not do) are not here.
"""
import os
import re
import shlex

SEPARATORS       = ";&|()\n"
SHELLS           = frozenset( { "bash", "sh", "dash", "zsh" } )
EVAL             = "eval"
WRAPPER_WORDS    = frozenset( { "sudo", "env", "exec", "nohup", "time", "command" } )
VALUE_OPTIONS    = frozenset( { "-o", "+o", "-O", "+O" } )
ASSIGNMENT       = re.compile( r"[A-Za-z_][A-Za-z0-9_]*=" )


def find_closing( text, start, opener, closer ):
    """
    Return the index of the closer of the span opened before `start`, or the text's length.

    Ensures:
        - A backslash hides the character after it; an opener inside the span must be closed first.
        - A span never closed runs to the end of the text.

    Raises:
        - nothing
    """
    depth, index = 1, start
    while index < len( text ):
        char = text[ index ]
        if char == "\\": index += 2; continue
        if opener and text.startswith( opener, index ): depth += 1; index += len( opener ); continue
        if char == closer:
            depth -= 1
            if depth == 0: return index
        index += 1
    return len( text )


def split_outside_quotes( line ):
    """
    Return ( parts, substitutions ) of one command line.

    Ensures:
        - A part ends at `;`, `&`, `|`, `(`, `)` or a new line that stands outside quotes; a separator inside quotes ends nothing.
        - A substitution is the text inside backticks or `$( )`, outside quotes or inside double quotes: the shell runs it.
        - Nothing inside single quotes is a substitution.
        - A quote never closed quotes the rest of the line.

    Raises:
        - nothing
    """
    parts, substitutions, current, quote, index = [], [], [], None, 0
    while index < len( line ):
        char = line[ index ]
        if char == "\\" and quote != "'":
            current.append( line[ index : index + 2 ] ); index += 2; continue
        if quote != "'" and ( char == "`" or line.startswith( "$(", index ) ):
            start = index + ( 1 if char == "`" else 2 )
            end   = find_closing( line, start, None, "`" ) if char == "`" else find_closing( line, start, "(", ")" )
            substitutions.append( line[ start : end ] )
            current.append( " " ); index = end + 1; continue
        if quote is None and char in "'\"": quote = char
        elif quote is not None and char == quote: quote = None
        elif quote is None and char in SEPARATORS:
            parts.append( "".join( current ) ); current = []; index += 1; continue
        current.append( char ); index += 1
    parts.append( "".join( current ) )
    return [ part for part in parts if part.strip() ], substitutions


def split_words( part ):
    """
    Return the words of one part with their quotes removed.

    Ensures:
        - A part the shell's rules cannot split is split on spaces.

    Raises:
        - nothing
    """
    try: return shlex.split( part )
    except ValueError: return part.split()


def find_handed_text( part ):
    """
    Return the text one part hands to a shell to run, or None.

    Ensures:
        - Leading `NAME=value` words and the wrapper words are skipped, and a program is named by its last path part.
        - `eval` hands over all its arguments, joined by spaces.
        - A shell hands over the word after its `-c`, alone or in a cluster of options such as `-lc`.
        - A shell given a script file, or no `-c`, hands over nothing.

    Raises:
        - nothing
    """
    words = split_words( part )
    while words and ( words[ 0 ] in WRAPPER_WORDS or ASSIGNMENT.match( words[ 0 ] ) ): words = words[ 1 : ]
    if not words: return None
    program, rest = os.path.basename( words[ 0 ] ), words[ 1 : ]
    if program == EVAL: return " ".join( rest ) or None
    if program not in SHELLS: return None
    index = 0
    while index < len( rest ):
        word = rest[ index ]
        if word in VALUE_OPTIONS: index += 2; continue
        if word.startswith( "--" ) and len( word ) > 2: index += 1; continue
        if word.startswith( "-" ) and len( word ) > 1:
            if "c" in word[ 1 : ]: return rest[ index + 1 ] if index + 1 < len( rest ) else None
            index += 1; continue
        return None
    return None


def list_judged_parts( line ):
    """
    Return every text of a command line that is judged as a command, outermost first.

    Ensures:
        - Each part of the line is judged alone.
        - Text handed to a shell, to `eval`, or held in backticks or `$( )` is itself divided and judged, to any depth.
        - Text that is only quoted is in no part of its own.

    Raises:
        - nothing
    """
    judged = []
    parts, substitutions = split_outside_quotes( line )
    for part in parts:
        judged.append( part.strip() )
        handed = find_handed_text( part )
        if handed is not None: judged.extend( list_judged_parts( handed ) )
    for text in substitutions: judged.extend( list_judged_parts( text ) )
    return judged


def list_programs( line ):
    """
    Return the program each judged part runs, by its last path part.

    Raises:
        - nothing
    """
    programs = []
    for part in list_judged_parts( line ):
        words = split_words( part )
        while words and ( words[ 0 ] in WRAPPER_WORDS or ASSIGNMENT.match( words[ 0 ] ) ): words = words[ 1 : ]
        if words: programs.append( os.path.basename( words[ 0 ] ) )
    return programs
