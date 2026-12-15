"""
All the data the act reader reads, each entry with its source.

It holds the nine reasons an act is opaque, the thirteen prefix grammars and the option table. It also holds the
small tables of the path grammar. Eight reasons are copied from the reference reader's constants in the act parser's
spec, Section 17. The ninth is copied from that spec's latest amendment. Every entry names its source, so a reviewer
can trace each option to its ruling or its stage-batch reading.
"""
import re
from dataclasses import dataclass, field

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
    ( "the program's name is a pattern the shell matches against files at run time", "spec, amendment of 2026-12-15: PROGRAM_PATTERN" ),
)

PREFIX_UNKNOWN  = OPAQUE_REASONS[ 2 ][ 0 ]
PREFIX_OPTION   = OPAQUE_REASONS[ 3 ][ 0 ]
PROGRAM_PATTERN = OPAQUE_REASONS[ 8 ][ 0 ]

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


# ---------------------------------------------------------------------------------------------------------------------
# The grammars' records (the stage-1 plan, B8). Every option maps to its source.
# ---------------------------------------------------------------------------------------------------------------------
RULED    = "spec, Section 9"
AMENDED  = "spec, amendment of 2026-12-15"
LONG     = "the stage-1 plan, B8: a long form the ruled table names as 'their long forms' (stage batch)"
BATCH    = "the stage-1 plan, B9: an option that takes a value (stage batch)"


@dataclass( frozen=True )
class PrefixGrammar:
    """
    How one prefix word reads its own words before the program (spec, Section 9).

    `valued` options take a value, joined or the next word. `flags` take none. `joined_only` options take a value
    only when it is joined to them, and otherwise stand for `default_value`. `leading_words` is how many words stand
    between the options and the program. `runs_nothing` options make the prefix describe and run nothing.
    `folder_options` set the folder the program runs in. `replacement_options` name the text `xargs` replaces.
    """
    source              : str
    valued              : dict = field( default_factory=dict )
    flags               : dict = field( default_factory=dict )
    joined_only         : dict = field( default_factory=dict )
    default_value       : str  = ""
    leading_words       : int  = 0
    number_option       : bool = False
    skips_assignments   : bool = False
    runs_nothing        : dict = field( default_factory=dict )
    unknown_tail        : bool = False
    folder_options      : dict = field( default_factory=dict )
    replacement_options : dict = field( default_factory=dict )


@dataclass( frozen=True )
class OptionGrammar:
    """
    The options of a program whose values must not be read as paths or as the pattern.

    `valued` options take one value, and `twice_valued` options take two. `pattern_options` mark the pattern as
    given, so every operand is a path. A `path_valued` option's value is itself a path. An option the grammar does
    not name takes no value: a program's options never make an act opaque.
    """
    source          : str
    valued          : dict = field( default_factory=dict )
    twice_valued    : dict = field( default_factory=dict )
    flags           : dict = field( default_factory=dict )
    pattern_options : dict = field( default_factory=dict )
    path_valued     : dict = field( default_factory=dict )


def name_each( options, source ):
    """
    Return a dict from each option of a space-separated text to one source.

    Requires:
        - options is a string of option words separated by blanks; source is a non-empty string

    Ensures:
        - every word of options is a key, mapped to source

    Raises:
        - nothing
    """
    return { option: source for option in options.split() }


# ---------------------------------------------------------------------------------------------------------------------
# The thirteen prefix words: the twelve of Section 9's table, and `builtin` (the amendment of 2026-12-15).
# ---------------------------------------------------------------------------------------------------------------------
PREFIX_GRAMMARS = {
    "sudo"    : PrefixGrammar( source=RULED,
                               valued={ **name_each( "-u -g -h -p -C -D -T -R -U -r -t --user --group --host --prompt --chdir", RULED ),
                                        **name_each( "--close-from --command-timeout --chroot --other-user --role --type", AMENDED ) },
                               flags={ **name_each( "-E -H -n -k -K -b -A -S -P -B", RULED ),
                                       **name_each( "--preserve-env --set-home --non-interactive --reset-timestamp --remove-timestamp "
                                                    "--background --askpass --stdin --preserve-groups --bell", LONG ) },
                               skips_assignments=True,
                               folder_options=name_each( "-D --chdir", "the stage-1 plan, B1: sudo -D and --chdir set the folder" ) ),
    "env"     : PrefixGrammar( source=RULED,
                               valued=name_each( "-u --unset -C --chdir", RULED ),
                               flags=name_each( "-i --ignore-environment -", RULED ),
                               skips_assignments=True,
                               folder_options=name_each( "-C --chdir", "the stage-1 plan, B1: env -C and --chdir set the folder" ) ),
    "exec"    : PrefixGrammar( source=RULED, valued=name_each( "-a", RULED ), flags=name_each( "-c -l", RULED ) ),
    "nohup"   : PrefixGrammar( source=RULED ),
    "time"    : PrefixGrammar( source=RULED, valued=name_each( "-f --format -o --output", RULED ), flags=name_each( "-p -v --verbose -a --append", RULED ) ),
    "command" : PrefixGrammar( source=RULED, flags=name_each( "-p", RULED ), runs_nothing=name_each( "-v -V", RULED ) ),
    "timeout" : PrefixGrammar( source=RULED, valued=name_each( "-s --signal -k --kill-after", RULED ),
                               flags=name_each( "--preserve-status --foreground -v --verbose", RULED ), leading_words=1 ),
    "nice"    : PrefixGrammar( source=RULED, valued=name_each( "-n --adjustment", RULED ), number_option=True ),
    "ionice"  : PrefixGrammar( source=RULED, valued=name_each( "-c --class -n --classdata", RULED ), flags=name_each( "-t --ignore", RULED ) ),
    "setsid"  : PrefixGrammar( source=RULED, flags=name_each( "-c --ctty -f --fork -w --wait", RULED ) ),
    "stdbuf"  : PrefixGrammar( source=RULED, valued=name_each( "-i --input -o --output -e --error", RULED ) ),
    "xargs"   : PrefixGrammar( source=RULED,
                               valued={ **name_each( "-n -I -P -L -d -s -E -a", RULED ),
                                        **name_each( "--max-args --max-procs --max-lines --delimiter --max-chars --eof --arg-file", LONG ) },
                               flags=name_each( "-0 --null -r --no-run-if-empty -t --verbose -x --exit", RULED ),
                               joined_only=name_each( "-i --replace", AMENDED ), default_value="{}",
                               unknown_tail=True,
                               replacement_options=name_each( "-I -i --replace", "spec, Section 9 and its amendment of 2026-12-15" ) ),
    "builtin" : PrefixGrammar( source=AMENDED ),
}

# ---------------------------------------------------------------------------------------------------------------------
# The option grammars of `head`, `tail` and the nine pattern programs (the stage-1 plan, B9; ruled 2026-12-15).
# ---------------------------------------------------------------------------------------------------------------------
GREP_GRAMMAR = OptionGrammar( source=BATCH,
                              valued=name_each( "-A -B -C -m -d -D -e -f --after-context --before-context --context --max-count --directories "
                                                "--devices --label --include --exclude --exclude-dir --exclude-from --binary-files --regexp --file", BATCH ),
                              pattern_options=name_each( "-e -f --regexp --file", "spec, Section 10" ),
                              path_valued=name_each( "-f --file --exclude-from", BATCH ) )

OPTION_GRAMMARS = {
    "head" : OptionGrammar( source=BATCH, valued=name_each( "-c -n --bytes --lines", "the stage-1 plan, B9" ) ),
    "tail" : OptionGrammar( source=BATCH, valued=name_each( "-c -n --bytes --lines", AMENDED + ": tail holds what head holds" ) ),
    "grep" : GREP_GRAMMAR,
    "egrep": GREP_GRAMMAR,
    "fgrep": GREP_GRAMMAR,
    "rg"   : OptionGrammar( source=BATCH,
                            valued=name_each( "-A -B -C -m -e -f -g -t -T -j -M -d -E -r --after-context --before-context --context --max-count --regexp "
                                              "--file --glob --iglob --type --type-not --type-add --threads --max-columns --max-depth --max-filesize "
                                              "--encoding --colors --sort --sortr --ignore-file --pre --pre-glob --replace --path-separator "
                                              "--context-separator --field-match-separator", BATCH ),
                            pattern_options=name_each( "-e -f --regexp --file", "spec, Section 10" ),
                            path_valued=name_each( "-f --file --ignore-file", BATCH ) ),
    "sed"  : OptionGrammar( source=BATCH, valued=name_each( "-e -f -l --expression --file --line-length", BATCH ),
                            pattern_options=name_each( "-e -f --expression --file", "spec, Section 10" ),
                            path_valued=name_each( "-f --file", BATCH ) ),
    "awk"  : OptionGrammar( source=BATCH, valued=name_each( "-F -v -f -i -l -E --field-separator --assign --file --include --load --exec", BATCH ),
                            pattern_options=name_each( "-f -E --file --exec", "spec, Section 10" ),
                            path_valued=name_each( "-f -E -i --file --exec --include", BATCH ) ),
    "gawk" : OptionGrammar( source=BATCH, valued=name_each( "-F -v -f -i -l -E -e --field-separator --assign --file --include --load --exec --source", BATCH ),
                            pattern_options=name_each( "-f -E -e --file --exec --source", "spec, Section 10" ),
                            path_valued=name_each( "-f -E -i --file --exec --include", BATCH ) ),
    "jq"   : OptionGrammar( source=BATCH, valued=name_each( "-f -L --from-file --indent", BATCH ),
                            twice_valued=name_each( "--arg --argjson --slurpfile --rawfile", BATCH ),
                            pattern_options=name_each( "-f --from-file", "spec, Section 10: jq's name for --file" ),
                            path_valued=name_each( "-f --from-file", BATCH ) ),
    "yq"   : OptionGrammar( source=BATCH, valued=name_each( "-I -o -p --indent --output-format --input-format --from-file", BATCH ),
                            pattern_options=name_each( "--from-file", "spec, Section 10: yq's name for --file" ),
                            path_valued=name_each( "--from-file", BATCH ) ),
}

# ---------------------------------------------------------------------------------------------------------------------
# The path grammar's small tables (spec, Section 10; the reference's constants in Section 17).
# ---------------------------------------------------------------------------------------------------------------------
SECTION_17 = "spec, Section 17"
SHELLS          = name_each( "bash sh dash zsh rbash", "the kernel's five shells, copied as data (decision 2)" )
FIND_RUNNERS    = name_each( "-exec -execdir -ok -okdir", SECTION_17 + ": FIND_RUNNERS" )
FIND_OWN        = name_each( "-H -L -P", "the stage-1 plan, B6" )
FIND_VALUED     = name_each( "-D", "the stage-1 plan, B6" )
PATTERN_FIRST   = name_each( "grep egrep fgrep rg sed awk gawk jq yq", SECTION_17 + ": PATTERN_FIRST" )
TEXT_ONLY       = name_each( "echo printf", SECTION_17 + ": TEXT_ONLY" )
GIT_VALUED      = name_each( "-C -c --git-dir --work-tree --namespace --super-prefix --config-env --exec-path", SECTION_17 + ": GIT_VALUED" )
GIT_FLAGS       = name_each( "--no-pager -p --paginate -P --bare --no-replace-objects --literal-pathspecs --glob-pathspecs --noglob-pathspecs "
                             "--icase-pathspecs --no-optional-locks --no-lazy-fetch", SECTION_17 + ": GIT_FLAGS" )
TEST_PROGRAMS   = name_each( "[ [[ test", "the stage-1 plan, B6" )
TEST_UNARY      = name_each( "-a -b -c -d -e -f -g -G -h -k -L -N -O -p -r -s -S -u -w -x", "the stage-1 plan, B6 (stage batch)" )
TEST_BINARY     = name_each( "-nt -ot -ef", "the stage-1 plan, B6 (stage batch)" )
TEST_OTHER_UNARY = name_each( "-n -z -v -R -o -t", "the stage-1 plan, B6: the unary operators whose operand is a string, a name or a number (stage batch)" )
