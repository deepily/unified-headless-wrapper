"""
The plain reader's tables: its nine refusals and the closed lists it reads by.

Copied from the plain reference in the act parser's spec, the amendment headed "a line that is only a redirection",
Section 6, at commit `dc051dc`. `TABLE_SOURCES` names, for every table, the amendment's section and the reference's name
for it. `SOURCES` is the reference's own table: the two programs that run a file's text in the shell itself. The
parser's own mechanics stay in the reader. Nothing here imports the full reader's tables.
"""

# ---------------------------------------------------------------------------------------------------------------------
# The nine refusals, each ruled on its own click: what the line holds, and how to rewrite it.
# ---------------------------------------------------------------------------------------------------------------------
PROGRAM_UNWRITTEN = "a program whose name is not written out"
CD_UNFOLLOWED     = "a cd the gate cannot follow"
FUNCTION          = "a function definition"
UNREADABLE        = "text the gate's parser cannot read"
SHELL_TEXT        = "commands handed to a shell as text"
SPLIT_WORD        = "a variable that follows other text of its word with no braces"
FIND_RUNS         = "a find that runs a program"
PREFIX_OPTION     = "a prefix word with an option the gate does not read"
NO_COMMAND        = "no command to run"

REWRITES = {
    PROGRAM_UNWRITTEN : "write the program's path out in full, or give it to a variable once at the head of the line (NAME=/path/to/program) and run it as $NAME",
    CD_UNFOLLOWED     : "put the cd at the head of the line as `cd <folder> &&`, outside any parentheses, loop or pipe",
    FUNCTION          : "run the commands one after another without defining a function",
    UNREADABLE        : "write the line more simply, one command after another joined by &&",
    SHELL_TEXT        : "write the commands themselves on the line, without bash -c, eval or a here-document around them",
    SPLIT_WORD        : "write it as ${NAME}",
    FIND_RUNS         : "pipe find's output to xargs followed by the program's name, or use find's own -delete",
    PREFIX_OPTION     : "run the program without that option; of the prefix words' options only env -u NAME and env -i are read",
    NO_COMMAND        : "leave the line out, or put it on the line of the command it serves",
}

# A line that holds several is refused for the first of these that it holds.
REASON_ORDER  = ( UNREADABLE, SPLIT_WORD, FUNCTION, SHELL_TEXT, FIND_RUNS, PREFIX_OPTION, PROGRAM_UNWRITTEN, CD_UNFOLLOWED, NO_COMMAND )
PLAIN_REFUSAL = "the gate reads only plain command lines, and this one holds {what}; {rewrite}, or ask your manager"

# ---------------------------------------------------------------------------------------------------------------------
# The subset: the kinds of node a plain line may hold. A function definition is outside it; so is any kind not named.
# ---------------------------------------------------------------------------------------------------------------------
SUBSET = frozenset( {
    "program", "list", "pipeline", "command", "command_name", "word", "number", "raw_string", "string", "string_content", "concatenation", "comment",
    "redirected_statement", "file_redirect", "file_descriptor", "negated_command",
    "simple_expansion", "expansion", "variable_name", "special_variable_name", "command_substitution", "variable_assignment", "variable_assignments",
    "declaration_command", "test_command", "binary_expression", "unary_expression", "test_operator", "ansi_c_string", "brace_expression", "subscript",
    "arithmetic_expansion", "regex", "extglob_pattern", "unset_command", "process_substitution", "parenthesized_expression", "postfix_expression",
    "heredoc_redirect", "heredoc_start", "heredoc_body", "heredoc_end", "heredoc_content", "herestring_redirect",
    "for_statement", "do_group", "while_statement", "if_statement", "elif_clause", "else_clause", "subshell", "compound_statement", "case_statement", "case_item",
    "c_style_for_statement", "ternary_expression",
} )

# ---------------------------------------------------------------------------------------------------------------------
# The closed list of readings: the prefix words in their bare form, and the short lists that say which words are no path.
# ---------------------------------------------------------------------------------------------------------------------
PREFIX_WORDS  = frozenset( { "sudo", "env", "exec", "nohup", "time", "command", "timeout", "nice", "ionice", "setsid", "stdbuf", "xargs", "builtin" } )
PREFIX_SKIPS  = { "timeout": 1 }                                                                   # words between a bare prefix and its program
ASSIGNING     = frozenset( { "env", "sudo" } )                                                     # prefixes that take NAME=value words first
TEXT_ONLY     = frozenset( { "echo", "printf" } )                                                  # their words are text
PATTERN_FIRST = frozenset( { "grep", "egrep", "fgrep", "rg", "sed", "awk", "gawk", "jq", "yq" } )   # their first operand is a pattern or a script
PATTERN_GIVEN = frozenset( { "-e", "-f", "--regexp", "--file", "--expression" } )                 # with one of these, every operand is a path
SHELLS        = frozenset( { "bash", "sh", "dash", "zsh", "rbash" } )
SHELL_VALUED  = frozenset( { "-o", "+o", "-O", "+O", "--rcfile", "--init-file" } )                # a shell's options that take a value
SHELL_INPUT   = frozenset( { "/dev/stdin", "/dev/fd/0", "/proc/self/fd/0" } )                    # names of a shell's own input
SOURCES       = frozenset( { "source", "." } )                                                     # they run a file's text in the shell itself
FIND_RUNNERS  = frozenset( { "-exec", "-execdir", "-ok", "-okdir" } )

PLAIN_REFERENCE = "the act parser's spec, amendment 'a line that is only a redirection', Section 6, commit dc051dc"
SUBSET_SECTION  = "the amendment 'the reader simplified to a plain subset'"

TABLE_SOURCES = {
    "REWRITES"      : SUBSET_SECTION + ", Section 4; " + PLAIN_REFERENCE + ": REWRITES",
    "REASON_ORDER"  : PLAIN_REFERENCE + ": REASON_ORDER",
    "PLAIN_REFUSAL" : SUBSET_SECTION + ", Section 4; " + PLAIN_REFERENCE + ": PLAIN_REFUSAL",
    "SUBSET"        : SUBSET_SECTION + ", Section 2; " + PLAIN_REFERENCE + ": SUBSET",
    "PREFIX_WORDS"  : SUBSET_SECTION + ", Section 3, the third reading; " + PLAIN_REFERENCE + ": PREFIX_WORDS",
    "PREFIX_SKIPS"  : SUBSET_SECTION + ", Section 3, the third reading; " + PLAIN_REFERENCE + ": PREFIX_SKIPS",
    "ASSIGNING"     : SUBSET_SECTION + ", Section 3, the third reading; " + PLAIN_REFERENCE + ": ASSIGNING",
    "TEXT_ONLY"     : SUBSET_SECTION + ", Section 3, the fourth reading; " + PLAIN_REFERENCE + ": TEXT_ONLY",
    "PATTERN_FIRST" : SUBSET_SECTION + ", Section 3, the fourth reading; " + PLAIN_REFERENCE + ": PATTERN_FIRST",
    "PATTERN_GIVEN" : SUBSET_SECTION + ", Section 3, the fourth reading; " + PLAIN_REFERENCE + ": PATTERN_GIVEN",
    "SHELLS"        : SUBSET_SECTION + ", Section 3, refused; " + PLAIN_REFERENCE + ": SHELLS",
    "SHELL_VALUED"  : "the amendment 'the plain reference repaired for the review of its plan'; " + PLAIN_REFERENCE + ": SHELL_VALUED",
    "SHELL_INPUT"   : "the amendment 'the plain reference repaired for the review of its plan'; " + PLAIN_REFERENCE + ": SHELL_INPUT",
    "SOURCES"       : "the amendment 'a source of the shell's own input', Section 1; " + PLAIN_REFERENCE + ": SOURCES",
    "FIND_RUNNERS"  : SUBSET_SECTION + ", Section 3, refused; " + PLAIN_REFERENCE + ": FIND_RUNNERS",
}


def build_plain_refusal( act ):
    """
    Return the sentence a persona reads when a line is refused.

    Requires:
        - act is a refused act: its `opaque` is one of the nine reasons

    Ensures:
        - returns the ruled sentence with the act's reason and that reason's rewrite filled in
        - the gate puts the rule's name before it

    Raises:
        - KeyError when the act's reason is not one of the nine
    """
    return PLAIN_REFUSAL.format( what=act.opaque, rewrite=REWRITES[ act.opaque ] )
