"""
The tool gate's rules, and every text a persona reads from them.

Each rule reads a call and the persona's registry row, and returns a reason or None. The call is a `GateCall`. `gate` decides among the rules; the route makes their effects.
Nothing here opens a file or reads the clock or a setting. The caller hands in the home folder, the key file, the Lupin address, the socket and the contract minimum.
An ask rule with a ticket store gets a `consult` function. The store has three methods: `find( persona_id, rule, key )`, `open( persona_id, rule, key, question )` and `consume( ticket_id )`.
"""
import os
import re
from dataclasses import dataclass, field, replace
from functools import partial

from uhw_kernel import builtin_tools, lupin_compat
from uhw_kernel.capacity import KERNEL_UNIT
from uhw_kernel.credential_rules import ( CALL_RULE, MODES as CREDENTIAL_MODES, PRINT_RULE, READ_RULE, expand_home, find_direct_call,
                                          find_key_file_read, is_environment_print, normalize_path, split_command )
from uhw_kernel.engine_account_host import ENGINE_SETTINGS_FILES, TOKEN_FOLDER
from uhw_kernel.engines.jetski_family import BINARIES
from uhw_kernel.gate_reader import ACTS, STRINGS, build_failed_match, list_text_programs, read_acts
from uhw_kernel.gate import APPROVED, ASK, CONTRACT_RULE, ENFORCE, OPENED, PENDING, REFUSED, Rule

CHIEF_OF_STAFF   = "chief_of_staff"
AGY              = "agy"
NO_SUBAGENTS_RULE, ENGINE_LOGIN_RULE, LIVENESS_RULE, DATABASE_RULE = "no_subagents", "engine_login", "liveness", "database"
HISTORY_RULE, KILL_RULE = "history", "kill"
# The rules that judge a command line, and the three of them the trust gate's rules stand in for under `acts` (the rules' seam, ruling 4).
KERNEL_LINE_RULES = ( ENGINE_LOGIN_RULE, READ_RULE, LIVENESS_RULE, DATABASE_RULE, HISTORY_RULE, KILL_RULE, PRINT_RULE, CALL_RULE )
STOOD_IN_FOR      = ( READ_RULE, HISTORY_RULE, PRINT_RULE )
SHELL_SHAPES     = ( "shell", "shell_input" )
LOGIN_WORDS      = frozenset( { "login", "logout", "auth" } )
LOGOUT_COMMAND   = "/logout"

# Every refusal says what a persona may not do and what to do instead. `gate` puts `<rule>: ` before each of these four.
DATABASE_REASON     = "a persona may not run commands against Lupin's database directly; use Lupin's API, or ask your manager"
LIVENESS_REASON     = "a persona may not stop the kernel, Lupin or its database; ask your manager"
NO_SUBAGENTS_REASON = "this role may not start in-process subagents; ask your manager for another persona"
ENGINE_LOGIN_REASON = "a persona may not sign the engine in or out, or edit its sign-in files; the sign-in is the operator's, so ask your manager"
CONTRACT_SENTENCE   = ( "The kernel was upgraded and this persona's tools are too old; every tool call is refused until this turn ends, "
                        "and the persona then restarts. Finish your turn." )
REASONS             = { DATABASE_RULE: DATABASE_REASON, LIVENESS_RULE: LIVENESS_REASON, NO_SUBAGENTS_RULE: NO_SUBAGENTS_REASON, ENGINE_LOGIN_RULE: ENGINE_LOGIN_REASON }
CREDENTIAL_READ_REASON  = "a persona may not read key files or credentials; use the tools on your list, or ask your manager"
CREDENTIAL_PRINT_REASON = "this command prints the environment or a variable that holds a key"
DIRECT_CALL_REASON      = "this command calls a Lupin server directly with a key"

# The four texts of a ticket, which stand without a rule's prefix.
TICKET_OPENED_TEXT   = "needs approval · ticket {ticket} · call ask_wait( \"{ticket}\" ); when it returns answered:yes, repeat this exact call"
TICKET_PENDING_TEXT  = "approval pending · ticket {ticket} · call ask_wait( \"{ticket}\" )"
TICKET_REFUSED_TEXT  = "refused by {answered_by}: {message}"
TICKET_USED_TEXT     = "approval {ticket} already used; ask again"
NO_REASON_GIVEN      = "no reason given"
UNREAD_LINES         = "the call's command line was never read"

# What `kill` and `liveness` protect, by the role of each container in the table of Lupin's containers.
CONTAINER_RULES      = { "dev_server": LIVENESS_RULE, "dev_database": LIVENESS_RULE, "test_server": KILL_RULE, "test_database": KILL_RULE }
KILL_COMMANDS        = frozenset( { "kill", "pkill", "killall" } )
STOPPING_VERBS       = frozenset( { "stop", "kill", "rm", "down", "restart" } )
ENTERING_VERBS       = frozenset( { "exec" } )
SERVICE_VERBS        = frozenset( { "stop", "start", "restart", "reload", "kill", "disable", "enable", "mask" } )
KERNEL_NAMES         = ( KERNEL_UNIT, KERNEL_UNIT.replace( "-", "_" ) )
DATABASE_CLIENTS     = frozenset( { "psql" } )
SQL_DESTRUCTION      = re.compile( r"\bDROP\s+(TABLE|DATABASE|SCHEMA|INDEX|VIEW|SEQUENCE|ROLE|USER|EXTENSION)\b|\bDELETE\s+FROM\b", re.IGNORECASE )
HISTORY_ACTS         = ( "push_force", "reset_hard", "checkout_discard", "rebase", "branch_delete", "tag_delete", "stash_drop", "stash_clear" )


@dataclass( frozen=True )
class GateCall:
    """
    One tool call as the rules read it.

    `engine` is `agy` or `jetski`. `tool` is the neutral name, or `other` for a tool no row names. `engine_tool` is the engine's own name.
    `from_subagent` is True when an engine subagent made the call; the same persona's rules judge it.
    `shapes` are the common shapes of `builtin_tools.build_gate_shapes`, empty for a call the table refuses.
    `arguments` are the call's neutral keys and `engine_arguments` are the engine's own.
    `acts` holds one list of acts for each command line of `find_command_texts`, in order; None means the lines were never read.
    """
    engine           : str
    tool             : str
    engine_tool      : str
    from_subagent    : bool
    shapes           : tuple
    arguments        : dict = field( default_factory=dict )
    engine_arguments : dict = field( default_factory=dict )
    acts             : tuple = None


@dataclass
class Ticket:
    """
    One approval ticket as an ask rule reads it from the store.

    `status` is `pending`, `answered` or `expired`; `answer` is `yes`, `no` or None; `consumed` is True once a repeat has spent a yes.
    """
    ticket_id   : str
    status      : str
    answer      : str | None = None
    answered_by : str | None = None
    message     : str | None = None
    consumed    : bool       = False


def build_gate_call( engine, engine_tool, arguments, workspace=None, from_subagent=False, with_acts=True ):
    """
    Build the call the rules read from one built-in call.

    Requires:
        - engine is a supported engine; arguments is a dict in the engine's own keys.

    Ensures:
        - `shapes` come from `builtin_tools.build_gate_shapes`, and are empty when that function refuses the call.
        - `tool` is the neutral name, or `other` for a name in no row.
        - With `with_acts` each command line is read by `read_acts`; without it `acts` is None, for a reader the caller runs.

    Raises:
        - nothing
    """
    verdict, shapes = builtin_tools.build_gate_shapes( engine, engine_tool, arguments, workspace )
    mapped = builtin_tools.map_tool_call( engine_tool, arguments, workspace )
    call   = GateCall( engine, mapped[ "tool" ], engine_tool, from_subagent, tuple( shapes ) if verdict == "shapes" else (),
                       mapped[ "arguments" ] if mapped[ "tool" ] != builtin_tools.OTHER else {}, arguments )
    if not with_acts: return call
    folder = find_folder_of( call, workspace )
    return replace( call, acts=tuple( read_acts( line, folder, None ) for line in find_command_texts( call ) ) )


def build_unknown_tool_reason( engine_tool, entry=None, tool_list=() ):
    """
    Build the reason for an unknown built-in tool, ending in what to use instead.

    Requires:
        - entry is the tool's "instead" entry in the table, `{ lupin_tool, plain }`, or None.
        - tool_list holds the names of the tools this persona was launched with.

    Ensures:
        - With an entry whose `lupin_tool` is on the persona's list, the words name that tool.
        - With an entry otherwise, the words are its `plain` sentence.
        - With no entry, the words are `DEFAULT_INSTEAD`.

    Raises:
        - nothing
    """
    if entry is None: instead = builtin_tools.DEFAULT_INSTEAD
    elif entry.get( "lupin_tool" ) and entry[ "lupin_tool" ] in tool_list: instead = f"use Lupin's {entry[ 'lupin_tool' ]} instead"
    else: instead = entry[ "plain" ]
    return f"the tool {engine_tool} is not one a persona may use on this engine; {instead}"


def build_ticket_text( state, ticket, used=False ):
    """
    Build the text a persona reads for one state of an approval ticket.

    Requires:
        - state is `opened`, `pending` or `refused`; ticket is a `Ticket`.
        - used is True for a refused repeat of a yes that was already spent.

    Ensures:
        - The four texts stand as the tool approvals spec words them, with no rule prefix.

    Raises:
        - ValueError for a state that has no text.
    """
    if state == OPENED:  return TICKET_OPENED_TEXT.format( ticket=ticket.ticket_id )
    if state == PENDING: return TICKET_PENDING_TEXT.format( ticket=ticket.ticket_id )
    if state != REFUSED: raise ValueError( state )
    if used: return TICKET_USED_TEXT.format( ticket=ticket.ticket_id )
    return TICKET_REFUSED_TEXT.format( answered_by=ticket.answered_by, message=ticket.message or NO_REASON_GIVEN )


def find_shapes( call, names ):
    """
    Return the call's shapes whose `shape` is one of names, in order.

    Ensures:
        - Returns a list, empty when none matches.

    Raises:
        - nothing
    """
    return [ shape for shape in call.shapes if shape[ "shape" ] in names ]


def list_judged_shapes( call ):
    """
    Return the call's shapes with every `shell_input` read as a `shell` shape.

    Ensures:
        - Typed text is judged exactly as a command line is, so one approval serves both.

    Raises:
        - nothing
    """
    return [ { "shape": "shell", "tool": "run_command", "arguments": { "command": shape.get( "command" ) or "", "cwd": None } }
             if shape[ "shape" ] == "shell_input" else shape for shape in call.shapes ]


def find_command_texts( call ):
    """
    Return every command line the call runs or sends, in order.

    Ensures:
        - Both `shell` and `shell_input` shapes are read in the same way.

    Raises:
        - nothing
    """
    return [ shape[ "arguments" ][ "command" ] for shape in list_judged_shapes( call ) if shape[ "shape" ] == "shell" and shape[ "arguments" ][ "command" ] ]


def list_shape_acts( call ):
    """
    Return ( shape, acts ) for each judged shape of the call, in order.

    Ensures:
        - A `shell` shape with a command line carries that line's acts; every other shape carries none.

    Raises:
        - nothing
    """
    pending = iter( call.acts or () )
    return [ ( shape, next( pending, [] ) if shape[ "shape" ] == "shell" and shape[ "arguments" ][ "command" ] else [] ) for shape in list_judged_shapes( call ) ]


def is_own_task( shape ):
    """
    Return whether a `task_kill` shape names the persona's own task.

    Every task `manage_task` reaches belongs to the persona's own conversation, so the answer is always True. Section 5 of the tool approvals spec and section 4 of the engine tools spec say so; planning may change this one function.

    Ensures:
        - Returns True.

    Raises:
        - nothing
    """
    return True


def match_unknown_tool( call, row ):
    """
    Return the reason for a tool in no row of the table, or an unknown `manage_task` action.

    Ensures:
        - The reason ends in the tool's "instead" entry, or the default words for a tool with no entry.
        - In this version no persona has Lupin's own tools, so the plain words always stand.

    Raises:
        - nothing
    """
    found = builtin_tools.find_unknown( call.engine, call.engine_tool, call.engine_arguments )
    if found is None: return None
    return build_unknown_tool_reason( call.engine_tool, builtin_tools.find_instead_entry( found[ 0 ] ) )


def match_contract( call, row, api_minimum ):
    """
    Return the contract's sentence when the row's contract number is too low or missing.

    Requires:
        - row has `client_api`, an integer or None.

    Ensures:
        - Returns `CONTRACT_SENTENCE` when `client_api` is None or below `api_minimum`; None otherwise.

    Raises:
        - nothing
    """
    return CONTRACT_SENTENCE if row.client_api is None or row.client_api < api_minimum else None


def match_no_subagents( call, row ):
    """
    Return the rule's reason for a `subagent` call from a role that may not start one.

    Ensures:
        - Matches every role but the chief of staff, and every role on AGY.
        - A call made by an engine subagent is judged like the persona's own.

    Raises:
        - nothing
    """
    if not find_shapes( call, ( "subagent", ) ): return None
    return NO_SUBAGENTS_REASON if row.role != CHIEF_OF_STAFF or row.engine == AGY else None


def is_engine_login( words ):
    """
    Return whether a command runs the engine's binary with `login`, `logout` or `auth`.

    Ensures:
        - A word names the binary when the last part of its path is in `BINARIES`, so `agy` and `/usr/local/bin/agy` match alike.

    Raises:
        - nothing
    """
    return any( os.path.basename( word ) in BINARIES and words[ index + 1 ] in LOGIN_WORDS for index, word in enumerate( words[ : -1 ] ) )


def is_sign_in_path( path, home ):
    """
    Return whether a path is the token folder, inside it, or a settings file.

    Ensures:
        - `~` and `$HOME` are expanded and the path is normalised first.

    Raises:
        - nothing
    """
    full   = normalize_path( expand_home( path, home ) )
    folder = normalize_path( os.path.join( home, TOKEN_FOLDER ) )
    return full == folder or full.startswith( folder + "/" ) or full in [ normalize_path( os.path.join( home, name ) ) for name in ENGINE_SETTINGS_FILES ]


def match_engine_login( call, row, home ):
    """
    Return the rule's reason for a sign-in, a sign-out or an edit of the sign-in files.

    Ensures:
        - A command line or typed text that runs the engine's binary with `login`, `logout` or `auth` first, or holds `/logout`, matches.
        - A `write` or `edit` of the token folder or of a file `ENGINE_SETTINGS_FILES` names matches.
        - Every role is judged alike.

    Raises:
        - nothing
    """
    for text in find_command_texts( call ):
        if LOGOUT_COMMAND in text: return ENGINE_LOGIN_REASON
    for part in list_command_parts( call ):
        if is_engine_login( split_command( part ) ): return ENGINE_LOGIN_REASON
    for shape in find_shapes( call, ( "write", "edit" ) ):
        if is_sign_in_path( shape[ "arguments" ][ "path" ] or "", home ): return ENGINE_LOGIN_REASON
    return None


def list_line_rules( decides ):
    """
    Return ( the kernel's line rules, whether `match_acts` is called ) for a deciding reader.

    Ensures:
        - `strings`: all eight, and the trust gate is not called.
        - `acts`: the five that are not stood in for.

    Raises:
        - nothing
    """
    if decides == STRINGS: return KERNEL_LINE_RULES, False
    return tuple( name for name in KERNEL_LINE_RULES if name not in STOOD_IN_FOR ), True


def match_credential_read( call, row, key_file, home, file_reads_only=False ):
    """
    Return the reason when any shape of the call reads a key file.

    Ensures:
        - Returns `CREDENTIAL_READ_REASON` with the pattern matched, or None.
        - With `file_reads_only`, as under `acts`, only a `read` shape is judged and no command line.

    Raises:
        - nothing
    """
    for shape, acts in list_shape_acts( call ):
        if file_reads_only and shape[ "shape" ] != "read": continue
        pattern = find_key_file_read( shape, key_file, home, acts )
        if pattern is not None: return f"{CREDENTIAL_READ_REASON} ({pattern})"
    return None


def match_credential_print( call, row ):
    """
    Return the reason when a command prints the environment or a variable that holds a key.

    Ensures:
        - Returns `CREDENTIAL_PRINT_REASON` or None.

    Raises:
        - nothing
    """
    return CREDENTIAL_PRINT_REASON if any( is_environment_print( shape, acts ) for shape, acts in list_shape_acts( call ) ) else None


def match_direct_call( call, row, lupin_url, socket_path ):
    """
    Return the reason when a command or a URL calls a Lupin server directly.

    Ensures:
        - Returns `DIRECT_CALL_REASON` with the word `find_direct_call` gives (`lupin`, `kernel` or `unknown`), or None.

    Raises:
        - nothing
    """
    for shape, acts in list_shape_acts( call ):
        word = find_direct_call( shape, lupin_url, socket_path, acts )
        if word is not None: return f"{DIRECT_CALL_REASON} ({word})"
    return None


def list_command_parts( call ):
    """
    Return every part of every command line the call runs or sends, each judged alone.

    Ensures:
        - A part is the text of one of the call's acts, in order.
        - The string reader divides text handed to a shell or `eval`, and text in backticks or `$( )`, to any depth; quoted text is not.

    Raises:
        - nothing
    """
    return [ act.text for acts in call.acts or () for act in acts ]


def list_part_programs( part ):
    """
    Return the programs one part may run, by their last path parts.

    Ensures:
        - A part with no prefix word runs its first word only, so `echo kill` runs `echo`.
        - A part that begins with a prefix word (`sudo`, `timeout`, `nice` and the rest) may run any later word, so `sudo echo kill` is judged as `kill`.

    Raises:
        - nothing
    """
    return list_text_programs( part )


def find_container_roles( words ):
    """
    Return the roles of the Lupin containers a command's words name, in the table's order.

    Ensures:
        - A container is named by a word that is its name exactly.

    Raises:
        - nothing
    """
    return [ role for role, name in lupin_compat.CONTAINERS.items() if name in words ]


def find_command_verb( words, program, verbs ):
    """
    Return the first verb of verbs that follows the program among the words, or None.

    Ensures:
        - The program is a word whose last path part is `program`.
        - Words before the program are ignored; every word after it is a candidate verb.

    Raises:
        - nothing
    """
    for index, word in enumerate( words ):
        if os.path.basename( word ) == program:
            for later in words[ index + 1 : ]:
                if later in verbs: return later
    return None


def list_stopped_roles( words ):
    """
    Return the roles of the containers a `docker` command stops, kills or removes.

    Ensures:
        - Returns the roles of the containers named, when the verb is one of `STOPPING_VERBS`; empty otherwise.

    Raises:
        - nothing
    """
    if find_command_verb( words, "docker", STOPPING_VERBS ) is None: return []
    return find_container_roles( words )


def list_entered_roles( words ):
    """
    Return the roles of the containers a `docker` command runs a program in.

    Ensures:
        - Returns the roles of the containers named, when the verb is one of `ENTERING_VERBS`; empty otherwise.
        - The verb is read as `list_stopped_roles` reads its own: any word after `docker`.

    Raises:
        - nothing
    """
    if find_command_verb( words, "docker", ENTERING_VERBS ) is None: return []
    return find_container_roles( words )


def is_kernel_stop( words, programs ):
    """
    Return whether a command kills the kernel or stops its unit.

    Ensures:
        - `kill`, `pkill` or `killall` with a word that names the kernel matches.
        - `systemctl` with a service verb and the kernel's unit matches, with or without `.service`.

    Raises:
        - nothing
    """
    names = [ word for word in words if any( word == name or word.startswith( name + "." ) or name in word for name in KERNEL_NAMES ) ]
    if not names: return False
    return any( program in KILL_COMMANDS for program in programs ) or find_command_verb( words, "systemctl", SERVICE_VERBS ) is not None


def match_liveness( call, row ):
    """
    Return the rule's reason for a command that stops the kernel or Lupin's live servers.

    Ensures:
        - Matches a stop of the kernel, and a stop, kill, removal or restart of a container whose role `CONTAINER_RULES` gives to `liveness`.
        - Near misses (`docker logs`, a container no role names) do not match.

    Raises:
        - nothing
    """
    for part in list_command_parts( call ):
        words = split_command( part )
        if is_kernel_stop( words, list_part_programs( part ) ) or any( CONTAINER_RULES[ role ] == LIVENESS_RULE for role in list_stopped_roles( words ) ): return LIVENESS_REASON
    return None


def is_database_command( words, text ):
    """
    Return whether a command reaches Lupin's database.

    It does when it runs `psql` or `alembic downgrade`, or runs anything in a database's container with `docker exec`.
    It also does when it carries destructive SQL aimed at the database.

    Ensures:
        - `psql` and `alembic` followed by `downgrade` match.
        - `docker exec` into a container whose role ends in `database` matches, whatever is run there.
        - `DROP` and `DELETE FROM` match only beside `psql`, a database container's name or the word `postgres`.

    Raises:
        - nothing
    """
    if any( program in DATABASE_CLIENTS for program in list_part_programs( text ) ): return True
    if find_command_verb( words, "alembic", { "downgrade" } ) is not None: return True
    if any( role.endswith( "database" ) for role in list_entered_roles( words ) ): return True
    names_database = bool( find_container_roles( words ) ) and any( role.endswith( "database" ) for role in find_container_roles( words ) ) or "postgres" in text.lower()
    return names_database and SQL_DESTRUCTION.search( text ) is not None


def match_database( call, row ):
    """
    Return the rule's reason for a command against Lupin's PostgreSQL.

    Ensures:
        - Matches `psql`, `alembic downgrade`, any `docker exec` into a database's container, and `DROP` or `DELETE` run against a database.

    Raises:
        - nothing
    """
    return DATABASE_REASON if any( is_database_command( split_command( part ), part ) for part in list_command_parts( call ) ) else None


def find_git_arguments( words ):
    """
    Return the words after `git` and its own options, or None when no `git` word is there.

    Ensures:
        - `-C <folder>` and `-c <setting>` are skipped with their values.

    Raises:
        - nothing
    """
    for index, word in enumerate( words ):
        if os.path.basename( word ) != "git": continue
        rest, skipped = [], False
        for later in words[ index + 1 : ]:
            if skipped: skipped = False
            elif not rest and later in ( "-C", "-c" ): skipped = True
            elif rest or not later.startswith( "-" ): rest.append( later )
        return rest
    return None


def find_history_act( words ):
    """
    Return ( act, target ) for a git command that rewrites history, or None.

    Ensures:
        - Acts are the names in `HISTORY_ACTS`; `-f`, `--force`, `--force-with-lease` and a `+` refspec are one act, `push_force`.
        - The target is the last word that is not an option; "" when there is none.

    Raises:
        - nothing
    """
    rest = find_git_arguments( words )
    if not rest: return None
    verb, tail = rest[ 0 ], rest[ 1 : ]
    options    = [ word for word in words if word.startswith( "-" ) ]
    targets    = [ word for word in tail if not word.startswith( "-" ) ]
    target     = targets[ -1 ] if targets else ""
    if verb == "push" and ( any( option in ( "-f", "--force" ) or option.startswith( "--force-with-lease" ) for option in options ) or any( word.startswith( "+" ) for word in targets ) ):
        return ( "push_force", target.lstrip( "+" ) )
    if verb == "reset" and "--hard" in options: return ( "reset_hard", target )
    if verb == "checkout" and "--" in words and targets and targets[ -1 ] == ".": return ( "checkout_discard", "." )
    if verb == "rebase": return ( "rebase", target )
    if verb == "branch" and "-D" in options: return ( "branch_delete", target )
    if verb == "tag" and ( "-d" in options or "--delete" in options ): return ( "tag_delete", target )
    if verb == "stash" and tail and tail[ 0 ] in ( "drop", "clear" ): return ( f"stash_{tail[ 0 ]}", tail[ 1 ] if len( tail ) > 1 else "" )
    return None


def find_work_folder( call, row ):
    """
    Return the folder a command runs in: the call's own, or else the persona's workspace.

    Ensures:
        - Text sent to a running command has no folder of its own and takes the workspace.

    Raises:
        - nothing
    """
    return find_folder_of( call, row.workspace )


def find_folder_of( call, workspace ):
    """
    Return the call's own folder, or else the workspace given.

    Raises:
        - nothing
    """
    for shape in find_shapes( call, ( "shell", ) ):
        if shape[ "arguments" ].get( "cwd" ): return shape[ "arguments" ][ "cwd" ]
    return workspace


def find_history_key( call, row ):
    """
    Return ( `history`, folder, act, target ) for the call's first history rewrite, or None.

    Ensures:
        - The key is the act, not the spelling, so `-f` and `--force` are one approval.
        - A command line and the same text sent to a running command give one key.
        - Each part of a compound line is judged alone, as `list_command_parts` gives it, so a rewrite after a connector or inside `bash -c` is found.

    Raises:
        - nothing
    """
    for part in list_command_parts( call ):
        found = find_history_act( split_command( part ) )
        if found is not None: return ( HISTORY_RULE, find_work_folder( call, row ), found[ 0 ], found[ 1 ] )
    return None


def is_process_stop_scoped( row, decides ):
    """
    Return whether the box is the scope of a process stop (TG-Decision-12).

    The process half of the `kill` rule then does not match.

    Requires:
        - decides is the deciding reader, `strings`, `observe` or `acts`.
        - row has `boxed` whenever decides is `acts`; it is not read under any other reader.

    Ensures:
        - True only under `acts` for a persona launched inside the box; the reader is read first, the row's own `boxed` second.

    Raises:
        - nothing
    """
    return decides == ACTS and row.boxed


def find_kill_key( call, row, decides=STRINGS ):
    """
    Return ( `kill`, kind, target ) for the first kill the call makes, or None.

    Requires:
        - decides is the deciding reader; `build_rules` binds it so the ticket key and the match read the same one.

    Ensures:
        - Covers `kill` and `pkill`, `task_kill` of a task that is not the persona's own, `systemctl` on a lupin unit, `docker rm`, `compose down`, and stopping a container of a role whose rule is `kill`.
        - A `task_kill` of the persona's own task never matches.
        - Under `acts`, for a boxed persona, `kill`, `pkill` and `killall` do not match, and the other checks of the same command part still run.

    Raises:
        - nothing
    """
    process_scoped = is_process_stop_scoped( row, decides )
    for shape in find_shapes( call, ( "task_kill", ) ):
        if not is_own_task( shape ): return ( KILL_RULE, "task", shape[ "task_id" ] )
    for part in list_command_parts( call ):
        words = split_command( part )
        killer = None if process_scoped else next( ( program for program in list_part_programs( part ) if program in KILL_COMMANDS ), None )
        if killer is not None: return ( KILL_RULE, "process", " ".join( words[ words.index( killer ) + 1 : ] if killer in words else [] ) )
        unit = next( ( word for word in words if word.startswith( "lupin" ) ), None )
        if unit is not None and find_command_verb( words, "systemctl", SERVICE_VERBS ) is not None: return ( KILL_RULE, "unit", unit )
        if find_command_verb( words, "docker", { "rm" } ) is not None: return ( KILL_RULE, "container", " ".join( find_container_names( words ) ) )
        if "compose" in words and "down" in words: return ( KILL_RULE, "compose", "down" )
        roles = [ role for role in list_stopped_roles( words ) if CONTAINER_RULES[ role ] == KILL_RULE ]
        if roles: return ( KILL_RULE, "container", lupin_compat.CONTAINERS[ roles[ 0 ] ] )
    return None


def find_container_names( words ):
    """
    Return the words that follow a docker verb and are not options.

    Ensures:
        - Returns the container names a `docker rm` removes; may be empty.

    Raises:
        - nothing
    """
    for index, word in enumerate( words ):
        if word == "rm": return [ later for later in words[ index + 1 : ] if not later.startswith( "-" ) ]
    return []


def match_history( call, row ):
    """
    Return the question's act as the ask rule's reason, or None.

    Ensures:
        - Matches `push --force`, `reset --hard`, `checkout -- .`, `rebase`, `branch -D`, `tag -d` and `stash drop` or `clear`.

    Raises:
        - nothing
    """
    key = find_history_key( call, row )
    return None if key is None else f"history rewrite: {key[ 2 ]} {key[ 3 ]}".rstrip()


def match_kill( call, row, decides=STRINGS ):
    """
    Return the act as the ask rule's reason, or None.

    Requires:
        - decides is the deciding reader, the same one `find_kill_key` is bound to.

    Ensures:
        - Matches every pattern `find_kill_key` names.

    Raises:
        - nothing
    """
    key = find_kill_key( call, row, decides )
    return None if key is None else f"stop or kill: {key[ 1 ]} {key[ 2 ]}".rstrip()


def build_question( row, key ):
    """
    Build the question a ticket asks the approver.

    Ensures:
        - Names the role and the persona, the act and its target, and ends in `Allow?`.

    Raises:
        - nothing
    """
    what = " ".join( str( part ) for part in key[ 1 : ] )
    return f"{row.role} {row.persona_id} wants to run an act of the {key[ 0 ]} rule: {what}. Allow?"


def build_consult( find_key, store ):
    """
    Build the `consult` function of an ask rule against a ticket store.

    Requires:
        - find_key( call, row ) returns the rule's approval key, a tuple whose first item is the rule's name.
        - store has `find`, `open` and `consume`; the held-turn watch also asks it `has_open_ticket( persona_id )`.

    Ensures:
        - The function returns ( state, ticket_id, text ). A new ticket is `opened`; a waiting one is `pending`.
        - An answered no, or an expired ticket, is `refused`; so is a yes already spent.
        - A yes not yet spent is spent now and is `approved`, with no text.

    Raises:
        - nothing
    """
    def consult( call, row ):
        """Consult the store for the ticket of this call's key and return its state, id and text."""
        key    = find_key( call, row )
        ticket = store.find( row.persona_id, key[ 0 ], key )
        if ticket is None:
            ticket = store.open( row.persona_id, key[ 0 ], key, build_question( row, key ) )
            return ( OPENED, ticket.ticket_id, build_ticket_text( OPENED, ticket ) )
        if ticket.status == "pending": return ( PENDING, ticket.ticket_id, build_ticket_text( PENDING, ticket ) )
        if ticket.status == "expired" or ticket.answer == "no": return ( REFUSED, ticket.ticket_id, build_ticket_text( REFUSED, ticket ) )
        if ticket.consumed: return ( REFUSED, ticket.ticket_id, build_ticket_text( REFUSED, ticket, used=True ) )
        store.consume( ticket.ticket_id )
        return ( APPROVED, ticket.ticket_id, None )
    return consult


def build_rules( home, key_file, lupin_url, socket_path, api_minimum, store=None, decides=STRINGS ):
    """
    Build the gate's rules for this kernel, in the order they are written.

    Requires:
        - home is the kernel account's home folder; key_file is `kernel lupin key file`; lupin_url is `kernel lupin url`.
        - socket_path is the kernel's own socket; api_minimum is the control API's lowest contract.
        - store is the ticket store, or None on a host that has none.
        - decides is the deciding reader, `strings` or `acts`.

    Ensures:
        - The contract's refusal and the enforce rules are enforce; `history` and `kill` are ask; the credential rules take `CREDENTIAL_MODES`.
        - `unknown_builtin_tool` is read second, after the contract's refusal.
        - With no store the ask rules have no `consult` and refuse plainly.
        - Under `strings` the eleven rules. Under `acts` the three that read no command line, the five line rules not stood in
          for, and `credential_read` for the file-reading tool only; the trust gate's matches join them call by call.

    Raises:
        - nothing
    """
    history = Rule( HISTORY_RULE, ASK, match_history, build_consult( find_history_key, store ) if store is not None else None )
    kill    = Rule( KILL_RULE, ASK, partial( match_kill, decides=decides ), build_consult( partial( find_kill_key, decides=decides ), store ) if store is not None else None )
    line_rules, reads_only = list_line_rules( decides )[ 0 ], decides == ACTS
    table = [
        Rule( CONTRACT_RULE, ENFORCE, lambda call, row: match_contract( call, row, api_minimum ) ),
        Rule( builtin_tools.UNKNOWN_TOOL_RULE, ENFORCE, match_unknown_tool ),
        Rule( NO_SUBAGENTS_RULE, ENFORCE, match_no_subagents ),
        Rule( ENGINE_LOGIN_RULE, ENFORCE, lambda call, row: match_engine_login( call, row, home ) ),
        Rule( READ_RULE, CREDENTIAL_MODES[ READ_RULE ], lambda call, row: match_credential_read( call, row, key_file, home, reads_only ) ),
        Rule( LIVENESS_RULE, ENFORCE, match_liveness ),
        Rule( DATABASE_RULE, ENFORCE, match_database ),
        history,
        kill,
        Rule( PRINT_RULE, CREDENTIAL_MODES[ PRINT_RULE ], match_credential_print ),
        Rule( CALL_RULE, CREDENTIAL_MODES[ CALL_RULE ], lambda call, row: match_direct_call( call, row, lupin_url, socket_path ) ),
    ]
    return [ rule for rule in table if rule.name not in KERNEL_LINE_RULES or rule.name in line_rules or rule.name == READ_RULE ]


def build_match_rule( match, store ):
    """
    Build the rule of the table that stands for one match of the trust gate.

    Requires:
        - match is a `RuleMatch`; store is the ticket store, or None.

    Ensures:
        - The rule holds the match's own text and key, bound when it is made.
        - An ask match with a store is consulted by the match's key.

    Raises:
        - nothing
    """
    consult = None
    if match.mode == ASK and store is not None: consult = build_consult( lambda call, row, key=match.key: key, store )
    return Rule( match.rule, match.mode, lambda call, row, text=match.text: text, consult )


def build_call_table( rules, call, matches, store=None ):
    """
    Build one call's table: the start's rules, then one rule for each trust gate match.

    Requires:
        - rules is what `build_rules` gave; matches is a list of `RuleMatch`.

    Ensures:
        - The rules of the start come first, so inside one mode `gate.order_rules` reads them first.
        - A call that carries a command line and no acts is a fault of the kernel: `gate_rules_failed` joins the table.

    Raises:
        - nothing
    """
    if call.acts is None and find_command_texts( call ): matches = [ build_failed_match( UNREAD_LINES ), *matches ]
    return [ *rules, *( build_match_rule( match, store ) for match in matches ) ]
