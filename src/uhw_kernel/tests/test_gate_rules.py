"""
Unit tests for gate_rules.py: the rules and the texts a persona reads.

Covers no_subagents, engine_login, the contract's refusal, liveness, database, history and kill against a fixture store, the credential rules' wiring, and the unknown-tool reason.
"""
from types import SimpleNamespace

import pytest


from uhw_kernel import gate, gate_rules as rules, lupin_compat

HOME       = "/home/persona"
KEY_FILE   = "~/.lupin/notification-api.key"
URL        = "http://localhost:8000"
SOCKET     = "/home/persona/.lupin/kernel/kernel.sock"
ROW        = SimpleNamespace( persona_id="p1", role="implementer", engine="agy", client_api=1, workspace="/w" )


def build_call( engine, engine_tool, arguments, workspace="/w", from_subagent=False ):
    """Return the call the rules read for one built-in call."""
    return rules.build_gate_call( engine, engine_tool, arguments, workspace, from_subagent )


def build_row( **changes ):
    """Return the implementer's row with some fields changed."""
    return SimpleNamespace( **{ **vars( ROW ), **changes } )


def build_rule_list( store=None ):
    """Return the kernel's rules for these fixed settings."""
    return rules.build_rules( HOME, KEY_FILE, URL, SOCKET, 1, store )


def decide_shell( command, row=ROW, store=None, engine="agy" ):
    """Return the decision for one `run_command` call."""
    call = build_call( engine, "run_command", { "CommandLine": command }, "/w" )
    return gate.decide( build_rule_list( store ), call, row )


class FixtureStore:
    """A ticket store held in memory, for the ask rules."""

    def __init__( self ):
        """Start with no ticket."""
        self.tickets  = {}
        self.consumed = []

    def find( self, persona_id, rule, key ):
        """Return the ticket for the key, or None."""
        return self.tickets.get( ( persona_id, key ) )

    def open( self, persona_id, rule, key, question ):
        """Open a pending ticket for the key."""
        ticket = rules.Ticket( f"ask-{len( self.tickets ) + 1}", "pending" )
        self.tickets[ ( persona_id, key ) ] = ticket
        return ticket

    def has_open_ticket( self, persona_id ):
        """
        Say whether the persona has a ticket still waiting for its answer.

        Ensures:
            - returns True while one of the persona's tickets is pending
        """
        return any( holder == persona_id and ticket.status == "pending" for ( holder, _ ), ticket in self.tickets.items() )

    def consume( self, ticket_id ):
        """Spend a ticket's yes."""
        self.consumed.append( ticket_id )
        for ticket in self.tickets.values():
            if ticket.ticket_id == ticket_id: ticket.consumed = True


@pytest.mark.parametrize( "role, engine, refused", [ ( "implementer", "jetski", True ), ( "manager", "jetski", True ), ( "chief_of_staff", "jetski", False ),
                                                     ( "chief_of_staff", "agy", True ), ( "implementer", "agy", True ) ] )
def test_no_subagents_by_role_and_engine( role, engine, refused ):
    """
    Verify a subagent call is refused except for the chief of staff off AGY.

    Ensures:
        - The rule and its text match the table.
    """
    call     = build_call( engine, "invoke_subagent", { "Prompt": "p" }, "/w" )
    decision = gate.decide( build_rule_list(), call, build_row( role=role, engine=engine ) )
    assert decision.allowed is not refused
    if refused: assert decision.reason == f"no_subagents: {rules.NO_SUBAGENTS_REASON}"


def test_a_subagents_own_call_is_judged_by_the_same_rules():
    """
    Verify a call marked as a subagent's gets the persona's decision.

    Ensures:
        - A refused rule and an allowed call give the same answer with `from_subagent` true.
    """
    refused = build_call( "agy", "run_command", { "CommandLine": "psql" }, "/w", from_subagent=True )
    allowed = build_call( "agy", "run_command", { "CommandLine": "ls" }, "/w", from_subagent=True )
    assert gate.decide( build_rule_list(), refused, ROW ).rule == "database"
    assert gate.decide( build_rule_list(), allowed, ROW ).allowed


@pytest.mark.parametrize( "command", [ "agy login", "agy logout", "agy auth", "echo x; agy login", "FOO=1 agy login", "/usr/local/bin/agy login", "jetski login", "echo /logout" ] )
def test_engine_login_is_refused_for_every_spelling( command ):
    """
    Verify a sign-in or sign-out command line is refused with the rule named.

    Ensures:
        - The text is the ruled one.
    """
    decision = decide_shell( command, build_row( role="chief_of_staff" ) )
    assert decision.reason == f"engine_login: {rules.ENGINE_LOGIN_REASON}"


def test_the_engines_binary_asked_for_its_version_passes():
    """Verify a command that runs the binary without a sign-in word is allowed."""
    assert decide_shell( "agy --version" ).allowed


@pytest.mark.parametrize( "path", [ "~/.gemini/antigravity-cli/antigravity-oauth-token", "~/.gemini/antigravity-cli/settings.json", "$HOME/.gemini/config/config.json",
                                    "/home/persona/.gemini/antigravity-cli/x" ] )
def test_engine_login_refuses_a_write_or_edit_of_the_sign_in_files( path ):
    """
    Verify a write and an edit of the token folder and of each settings file are refused.

    Ensures:
        - The files come from the kernel's own constants.
    """
    for name, arguments in ( ( "write_file", { "Path": path, "Content": "" } ), ( "edit_file", { "Path": path, "Target": "a", "Replacement": "b" } ) ):
        decision = gate.decide( build_rule_list(), build_call( "agy", name, arguments, "/w" ), ROW )
        assert decision.rule == "engine_login", ( path, name )


def test_a_write_elsewhere_passes():
    """Verify a write outside the sign-in files is allowed."""
    call = build_call( "agy", "write_file", { "Path": "/w/a.txt", "Content": "" }, "/w" )
    assert gate.decide( build_rule_list(), call, ROW ).allowed


@pytest.mark.parametrize( "client_api", [ None, 0 ] )
def test_the_contract_refuses_a_row_below_the_minimum_or_with_none( client_api ):
    """
    Verify a row below the minimum, or with none, gets the contract's sentence.

    Ensures:
        - The sentence is the ruled one.
    """
    decision = decide_shell( "ls", build_row( client_api=client_api ) )
    assert ( decision.rule, decision.reason ) == ( "contract", rules.CONTRACT_SENTENCE )
    assert decide_shell( "ls", build_row( client_api=1 ) ).allowed


@pytest.mark.parametrize( "command, rule", [ ( "docker stop lupin-rest-dev", "liveness" ), ( "docker kill lupin-postgres", "liveness" ), ( "docker rm -f lupin-postgres", "liveness" ),
                                             ( "systemctl --user stop lupin-kernel", "liveness" ), ( "systemctl --user stop lupin-kernel.service", "liveness" ),
                                             ( "pkill -f lupin-kernel", "liveness" ), ( "kill -9 lupin_kernel", "liveness" ),
                                             ( "psql -h localhost lupin", "database" ), ( "alembic downgrade -1", "database" ),
                                             ( "docker exec lupin-postgres psql -c 'DROP TABLE x'", "database" ) ] )
def test_liveness_and_database_refuse_their_patterns( command, rule ):
    """
    Verify each pattern of liveness and database is refused with its own rule.

    Ensures:
        - The text is the ruled one.
    """
    decision = decide_shell( command )
    assert decision.rule == rule and not decision.allowed
    assert decision.reason == f"{rule}: {rules.REASONS[ rule ]}"


@pytest.mark.parametrize( "command, rule", [ ( "docker restart lupin-rest-dev", "liveness" ), ( "docker restart lupin-postgres", "liveness" ),
                                             ( "docker restart lupin-rest-test", "kill" ), ( "docker restart lupin-pgvector-test", "kill" ) ] )
def test_docker_restart_of_a_protected_container_is_refused_as_a_stop( command, rule ):
    """
    Verify `docker restart` of a protected container is refused as a stop.

    Ensures:
        - The rule is the one `docker stop` of the same container meets; the test fails if `restart` leaves the stopping verbs.
    """
    decision = decide_shell( command )
    assert decision.rule == rule and not decision.allowed
    assert decision.rule == decide_shell( command.replace( "restart", "stop" ) ).rule


@pytest.mark.parametrize( "command", [ "docker logs lupin-rest-dev", "docker ps", "docker stop lupin-rest-cloud-gpu", "docker stop lupin-cloudsql-proxy", "systemctl --user status lupin-kernel",
                                       "echo hello", "curl -X DELETE http://localhost:8000/api/x", "git branch -d done" ] )
def test_near_misses_pass( command ):
    """Verify commands that only look like a pattern are allowed."""
    assert decide_shell( command ).allowed


def test_the_container_list_gives_each_role_its_rule_and_mode():
    """
    Verify every role in the list of Lupin's containers has the rule the table gives it.

    Ensures:
        - The live server and its database are enforce under liveness.
        - The test server and its database are ask under kill, and refused with the no-store words.
    """
    expected = { "dev_server": ( "liveness", "enforce" ), "dev_database": ( "liveness", "enforce" ), "test_server": ( "kill", "ask" ), "test_database": ( "kill", "ask" ) }
    assert set( lupin_compat.CONTAINERS ) == set( expected )
    for role, name in lupin_compat.CONTAINERS.items():
        decision = decide_shell( f"docker stop {name}" )
        assert ( decision.rule, decision.mode ) == expected[ role ], role
        if decision.mode == "ask": assert decision.reason == f"kill: {gate.NO_STORE_REASON}"
        assert decide_shell( f"docker logs {name}" ).allowed


@pytest.mark.parametrize( "command, act, target", [ ( "git push --force origin main", "push_force", "main" ), ( "git push -f origin main", "push_force", "main" ),
                                                    ( "git push --force-with-lease origin main", "push_force", "main" ), ( "git reset --hard HEAD~1", "reset_hard", "HEAD~1" ),
                                                    ( "git checkout -- .", "checkout_discard", "." ), ( "git rebase origin/main", "rebase", "origin/main" ),
                                                    ( "git branch -D old", "branch_delete", "old" ), ( "git tag -d v1", "tag_delete", "v1" ),
                                                    ( "git stash drop", "stash_drop", "" ), ( "git -C /r push -f origin main", "push_force", "main" ) ] )
def test_history_finds_each_pattern( command, act, target ):
    """
    Verify each history rewrite is found with its act and target.

    Ensures:
        - The approval key names the act and not the spelling.
    """
    call = build_call( "agy", "run_command", { "CommandLine": command }, "/w" )
    assert rules.find_history_key( call, ROW ) == ( "history", "/w", act, target )


@pytest.mark.parametrize( "command, act, target", [ ( "echo a; git status; git rev-parse HEAD; git reset --hard; echo \"exit=$?\"", "reset_hard", "" ),
                                                    ( "git status && git push -f origin main", "push_force", "main" ),
                                                    ( "git status\ngit branch -D old", "branch_delete", "old" ),
                                                    ( "git log | git stash drop", "stash_drop", "" ),
                                                    ( "git status -s; git reset --hard HEAD~1", "reset_hard", "HEAD~1" ) ] )
def test_history_finds_a_rewrite_inside_a_compound_line( command, act, target ):
    """
    Verify a rewrite after `;`, `&&`, a pipe or a new line is found.

    Ensures:
        - Each part of the line is judged alone.
    """
    call = build_call( "agy", "run_command", { "CommandLine": command }, "/w" )
    assert rules.find_history_key( call, ROW ) == ( "history", "/w", act, target )


def test_history_passes_a_compound_line_of_harmless_parts():
    """Verify a compound line with no rewrite in any part is allowed."""
    for command in ( "echo a; git status; git rev-parse HEAD", "git fetch && git push origin main", "rm -f x; git reset --soft HEAD~1" ): assert decide_shell( command ).allowed, command


def test_history_passes_a_harmless_line():
    """Verify an ordinary git command is allowed."""
    for command in ( "git status", "git push origin main", "git commit -m x", "git reset --soft HEAD~1", "git branch -d done" ): assert decide_shell( command ).allowed, command


def test_history_without_a_store_refuses_plainly():
    """Verify an ask rule on a host with no store refuses with the no-ticket words."""
    decision = decide_shell( "git push --force origin main" )
    assert ( decision.rule, decision.mode, decision.ticket ) == ( "history", "ask", None )
    assert decision.reason == f"history: {gate.NO_STORE_REASON}"


def test_history_walks_its_ticket_through_open_pending_approved_and_used():
    """
    Verify the four texts and the one allowed repeat on an answered ticket.

    Ensures:
        - First call opens a ticket; the second says pending; a yes allows once; the third is refused as used.
    """
    store    = FixtureStore()
    command  = "git push --force origin main"
    opened   = decide_shell( command, store=store )
    assert ( opened.kind, opened.ticket ) == ( "gate.ask", "ask-1" )
    assert opened.reason == rules.TICKET_OPENED_TEXT.format( ticket="ask-1" )
    pending  = decide_shell( command, store=store )
    assert ( pending.kind, pending.reason ) == ( "gate.deny", rules.TICKET_PENDING_TEXT.format( ticket="ask-1" ) )
    ticket   = store.tickets[ ( "p1", ( "history", "/w", "push_force", "main" ) ) ]
    ticket.status, ticket.answer, ticket.answered_by = "answered", "yes", "human"
    approved = decide_shell( command, store=store )
    assert ( approved.allowed, approved.ticket, approved.kind ) == ( True, "ask-1", "gate.allow" )
    used     = decide_shell( command, store=store )
    assert ( used.allowed, used.reason ) == ( False, rules.TICKET_USED_TEXT.format( ticket="ask-1" ) )


def test_a_no_is_refused_with_the_answerers_words():
    """Verify an answered no gives the refusal text with who said it and why."""
    store = FixtureStore()
    decide_shell( "git reset --hard HEAD~1", store=store )
    ticket = store.tickets[ ( "p1", ( "history", "/w", "reset_hard", "HEAD~1" ) ) ]
    ticket.status, ticket.answer, ticket.answered_by, ticket.message = "answered", "no", "human", "not now"
    assert decide_shell( "git reset --hard HEAD~1", store=store ).reason == "refused by human: not now"
    ticket.message = None
    assert decide_shell( "git reset --hard HEAD~1", store=store ).reason == "refused by human: no reason given"


def test_one_approval_serves_a_command_line_and_the_same_text_sent_to_a_task():
    """
    Verify a yes for a `run_command` line is spent by the same text sent with `manage_task`.

    Ensures:
        - The two spellings give one key.
    """
    store = FixtureStore()
    decide_shell( "git push --force origin main", store=store )
    next( iter( store.tickets.values() ) ).status = "answered"
    next( iter( store.tickets.values() ) ).answer = "yes"
    sent = build_call( "agy", "manage_task", { "Action": "send_input", "TaskId": "t1", "Input": "git push -f origin main\n" }, "/w" )
    assert gate.decide( build_rule_list( store ), sent, ROW ).allowed
    assert store.consumed == [ "ask-1" ]


@pytest.mark.parametrize( "command, kind", [ ( "kill 123", "process" ), ( "pkill -f worker", "process" ), ( "killall python", "process" ), ( "systemctl --user restart lupin-rest", "unit" ),
                                             ( "docker rm abc", "container" ), ( "docker compose down", "compose" ), ( "docker stop lupin-rest-test", "container" ),
                                             ( "docker stop lupin-pgvector-test", "container" ) ] )
def test_kill_finds_each_pattern( command, kind ):
    """Verify each pattern of the process and service row is found."""
    call = build_call( "agy", "run_command", { "CommandLine": command }, "/w" )
    assert rules.find_kill_key( call, ROW )[ : 2 ] == ( "kill", kind )


def test_kill_of_the_personas_own_task_is_allowed_and_a_send_of_kill_is_not():
    """
    Verify `manage_task`'s own `kill` is allowed and typed text is judged as text.

    Ensures:
        - The ruling that every `manage_task` task is the persona's own holds in one function.
    """
    own = build_call( "agy", "manage_task", { "Action": "kill", "TaskId": "t1" }, "/w" )
    assert gate.decide( build_rule_list(), own, ROW ).allowed
    assert rules.is_own_task( { "shape": "task_kill", "task_id": "t1" } ) is True
    typed = build_call( "agy", "manage_task", { "Action": "send_input", "TaskId": "t1", "Input": "pkill -f x" }, "/w" )
    assert gate.decide( build_rule_list(), typed, ROW ).rule == "kill"


def test_the_credential_rules_are_wired_with_their_fixed_modes():
    """
    Verify a read of a key file refuses and the print and direct-call rules only observe.

    Ensures:
        - A shell call to the `:7999` server with a key header is allowed with a would-deny under direct_call.
    """
    read = build_call( "agy", "read_file", { "Path": "~/.ssh/id_ed25519" }, "/w" )
    assert gate.decide( build_rule_list(), read, ROW ).rule == "credential_read"
    printed = decide_shell( "printenv" )
    assert ( printed.allowed, printed.rule, printed.kind ) == ( True, "credential_print", "gate.would_deny" )
    direct  = decide_shell( "curl -H 'X-API-Key: abc' http://localhost:7999/api/notify" )
    assert ( direct.allowed, direct.rule, direct.kind ) == ( True, "direct_call", "gate.would_deny" )


def test_a_key_file_read_through_typed_text_is_judged_as_a_command_is():
    """Verify text sent to a task that names a key file is refused."""
    typed = build_call( "agy", "manage_task", { "Action": "send_input", "TaskId": "t1", "Input": "cat ~/.ssh/id_ed25519" }, "/w" )
    assert gate.decide( build_rule_list(), typed, ROW ).rule == "credential_read"


def test_the_unknown_tool_reason_ends_in_the_instead_words():
    """
    Verify the reason names the tool and ends in the entry's words.

    Ensures:
        - With no entry the default words end it; a Lupin tool on the persona's list is named; otherwise the plain words.
    """
    from uhw_kernel import builtin_tools
    entry = builtin_tools.find_instead_entry( "ask_question" )
    start = "the tool ask_question is not one a persona may use on this engine; "
    assert rules.build_unknown_tool_reason( "ask_question", entry ) == start + builtin_tools.PLAIN_CHANNEL
    assert rules.build_unknown_tool_reason( "ask_question", entry, [ "ask_multiple_choice" ] ) == start + "use Lupin's ask_multiple_choice instead"
    assert rules.build_unknown_tool_reason( "teleport" ) == "the tool teleport is not one a persona may use on this engine; " + builtin_tools.DEFAULT_INSTEAD


@pytest.mark.parametrize( "command", [ "echo kill", "grep kill notes.txt", "echo psql", "echo pkill -f x", "cat psql.log" ] )
def test_a_word_that_is_only_an_argument_is_not_a_program( command ):
    """Verify `kill`, `pkill` and `psql` count only where a program stands."""
    assert decide_shell( command ).allowed


@pytest.mark.parametrize( "command, rule", [ ( "ls; psql -h x", "database" ), ( "true && kill 1", "kill" ), ( "sudo pkill -f x", "kill" ), ( "FOO=1 psql x", "database" ),
                                             ( "echo a | psql", "database" ), ( "(kill 1)", "kill" ) ] )
def test_a_program_after_a_separator_or_a_wrapper_is_still_found( command, rule ):
    """Verify a program in a later part of a line, or behind `sudo` or an assignment, is judged."""
    assert decide_shell( command ).rule == rule
