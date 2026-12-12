"""
Which texts of a command line the tool gate judges as commands (rows 343 and 347).

It answers one question for every command rule: which texts of a command line are judged as commands.
Text is judged when it is run as a command; text that is only quoted is not judged.
Dependency-free. The rules themselves (what a judged part may not do) are not here.
"""
import os
import re
import shlex

SEPARATORS       = ";&|()\n"
SHELLS           = frozenset( { "bash", "sh", "dash", "zsh", "rbash" } )
EVAL             = "eval"
PREFIX_WORDS     = frozenset( { "sudo", "env", "exec", "nohup", "time", "command", "timeout", "nice", "ionice", "setsid", "stdbuf", "xargs" } )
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
        - A quote never closed is read as though it had not been opened, so the text after it is divided and judged.

    Raises:
        - nothing
    """
    parts, substitutions, current, quote, opened, index = [], [], [], None, 0, 0
    while index < len( line ):
        char = line[ index ]
        if char == "\\" and quote != "'":
            current.append( line[ index : index + 2 ] ); index += 2; continue
        if quote != "'" and ( char == "`" or line.startswith( "$(", index ) ):
            start = index + ( 1 if char == "`" else 2 )
            end   = find_closing( line, start, None, "`" ) if char == "`" else find_closing( line, start, "(", ")" )
            substitutions.append( line[ start : end ] )
            current.append( " " ); index = end + 1; continue
        if quote is None and char in "'\"": quote, opened = char, index
        elif quote is not None and char == quote: quote = None
        elif quote is None and char in SEPARATORS:
            parts.append( "".join( current ) ); current = []; index += 1; continue
        current.append( char ); index += 1
    if quote is not None: return split_outside_quotes( line[ : opened ] + " " + line[ opened + 1 : ] )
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


def list_program_words( part ):
    """
    Return ( program, arguments ) for every word of one part that may be the program it runs.

    Ensures:
        - Leading `NAME=value` words are skipped, and a program is named by its last path part.
        - A part that begins with no prefix word runs its first word, and only that.
        - A part that begins with a prefix word (`sudo`, `timeout` and the rest) may run any later word: each is tried, so the prefix's own options and values need no reading.

    Raises:
        - nothing
    """
    words = split_words( part )
    while words and ASSIGNMENT.match( words[ 0 ] ): words = words[ 1 : ]
    if not words: return []
    if os.path.basename( words[ 0 ] ) not in PREFIX_WORDS: return [ ( os.path.basename( words[ 0 ] ), words[ 1 : ] ) ]
    return [ ( os.path.basename( word ), words[ index + 1 : ] ) for index, word in enumerate( words ) ]


def find_shell_text( arguments ):
    """
    Return the text a shell's arguments hand it to run, or None.

    Ensures:
        - `-c` is found alone or in a cluster of options such as `-lc`, after long options and after `-o`, `+o`, `-O`, `+O` with their values.
        - Once `-c` is seen, the text is the first later word that is not an option.
        - A shell given a script file, or no `-c`, hands over nothing.

    Raises:
        - nothing
    """
    seen, index = False, 0
    while index < len( arguments ):
        word = arguments[ index ]
        if word in VALUE_OPTIONS: index += 2; continue
        if len( word ) > 1 and word[ 0 ] in "-+":
            if word[ 0 ] == "-" and not word.startswith( "--" ) and "c" in word[ 1 : ]: seen = True
            index += 1; continue
        return word if seen else None
    return None


def list_handed_texts( part ):
    """
    Return every text one part hands to a shell or to `eval` to run.

    Ensures:
        - `eval` hands over all its arguments, joined by spaces.
        - A shell hands over what `find_shell_text` finds.

    Raises:
        - nothing
    """
    handed = []
    for program, arguments in list_program_words( part ):
        if program == EVAL and arguments: handed.append( " ".join( arguments ) )
        elif program in SHELLS:
            text = find_shell_text( arguments )
            if text is not None: handed.append( text )
    return handed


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
        for handed in list_handed_texts( part ): judged.extend( list_judged_parts( handed ) )
    for text in substitutions: judged.extend( list_judged_parts( text ) )
    return judged


def list_programs( line ):
    """
    Return every program the judged parts of a line may run, by its last path part.

    Raises:
        - nothing
    """
    return [ program for part in list_judged_parts( line ) for program, arguments in list_program_words( part ) ]
