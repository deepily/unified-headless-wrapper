"""
The hook shim: the one file the engine runs as the PreToolUse hook.

It uses the standard library only, and nothing of the kernel but its clock. It reads one JSON payload on standard input. It asks the kernel's gate over the Unix socket, prints one verdict and exits 0. It holds the functions of two reference modules, `jetski_family_hook.py` and `unreachable_policy.py`, copied into this one file. The kernel imports the shared functions from here, so the shim's limit and its own deadline cannot drift apart.
"""
import json
import os
import sys
import time

RETRY_SECONDS_VARIABLE       = "LUPIN_GATE_RETRY_SECONDS"
DECISION_VARIABLE            = "LUPIN_GATE_UNREACHABLE"
ALLOW, DENY                  = "allow", "deny"
HOOK_LIMIT_MARGIN_SECONDS    = 10      # the hook's limit is the retry seconds plus this
SHIM_DEADLINE_MARGIN_SECONDS = 3       # the shim's own deadline falls this long before the engine's limit
REQUEST_SECONDS              = 5       # no answer within this long is a failure
RETRY_INTERVAL_SECONDS       = 1
ANSWERED, RETRY, UNREACHABLE = "answered", "retry", "unreachable"
REFUSED_CONNECTION, MISSING_SOCKET = "refused_connection", "missing_socket"     # what an attempt reports beside a status
KEPT_LINES_FILE              = "gate-unreachable.jsonl"
UNREACHABLE_SETTING          = "kernel gate unreachable decision"      # `deny` in the `[default]` block; a host's own block may say `allow`
UNREACHABLE_RULE             = "kernel_unreachable"
UNREACHABLE_REASON           = "kernel_unreachable: no tool may run while the kernel cannot be reached; end your turn and say so in your reply"

PERSONA_VARIABLE, ENGINE_VARIABLE, SOCKET_VARIABLE = "LUPIN_PERSONA_ID", "LUPIN_ENGINE", "LUPIN_KERNEL_SOCKET"
BUILD_VARIABLE, CONTRACT_VARIABLE                  = "LUPIN_CLIENT_BUILD", "LUPIN_CLIENT_API"
ZONE_VARIABLE                = "LUPIN_APP_TIMEZONE"
ZONE_SETTING                 = "app timezone"
SELF_TEST_ARGUMENT           = "--self-test"
SELF_TEST_ANSWER             = { "self_test": "ok" }
NO_REASON_GIVEN              = "refused by the kernel's tool gate, which gave no reason; ask your manager"
STATE_FOLDER                 = os.path.join( ".lupin", "kernel", "personas" )


class DeadlineReached( Exception ):
    """Raised in the handler by the shim's own alarm; the handler prints the policy's verdict."""


def read_unreachable_decision( setting_value ):
    """
    Kernel side, at the launch: give `LUPIN_GATE_UNREACHABLE`'s value.

    Ensures:
        - Returns "allow" only when the setting says exactly `allow`.
        - Every other value, a missing one included, gives "deny".
        - No code compares the host's class: a host allows because its own block of the settings says so.
    """
    return ALLOW if setting_value == ALLOW else DENY


def must_record_at_start( setting_value ):
    """
    Kernel side, at every start: say whether the kernel records an allowing gate.

    Ensures:
        - Returns True exactly when `read_unreachable_decision` gives "allow".
    """
    return read_unreachable_decision( setting_value ) == ALLOW


def render_hook_limit( retry_seconds ):
    """
    Kernel side, at the launch: give `hooks.json`'s `timeout`, in seconds.

    Ensures:
        - Returns the retry seconds plus the hook limit margin.
    """
    return retry_seconds + HOOK_LIMIT_MARGIN_SECONDS


def get_shim_deadline( retry_seconds ):
    """
    Give the seconds from the shim's start by which it prints a verdict.

    Ensures:
        - Returns the hook's limit less the deadline margin.
    """
    return render_hook_limit( retry_seconds ) - SHIM_DEADLINE_MARGIN_SECONDS


def read_policy( environment ):
    """
    Read the window and the decision from the spawn's environment.

    Ensures:
        - Returns ( retry_seconds, decision ).
        - A missing or unreadable variable, either one, gives ( 0, "deny" ): refuse after no wait.
    """
    seconds, decision = environment.get( RETRY_SECONDS_VARIABLE, "" ), environment.get( DECISION_VARIABLE, "" )
    if not seconds.isdigit() or decision not in ( ALLOW, DENY ): return 0, DENY
    return int( seconds ), decision


def classify_attempt( outcome ):
    """
    Sort one attempt at `POST /gate`.

    Requires:
        - outcome is an HTTP status, the refused-connection word, the missing-socket word, or anything else for any other failure.

    Ensures:
        - A 200 is the answered kind.
        - A refused connection, a missing socket and a 503 are the retry kind.
        - Everything else is the unreachable kind, decided at once.
    """
    if outcome == 200: return ANSWERED
    if outcome in ( REFUSED_CONNECTION, MISSING_SOCKET, 503 ): return RETRY
    return UNREACHABLE


def await_answer( attempt, retry_seconds, decision, read_clock, sleep ):
    """
    Ask the gate, retrying each second inside the window, then let the policy decide.

    Requires:
        - attempt( seconds ) returns ( outcome, answer ) within `seconds`.
        - read_clock() returns monotonic seconds; sleep( seconds ) waits.

    Ensures:
        - Returns ( "gate", answer, None ) when an attempt is answered.
        - Returns ( "policy", decision, waited_ms ) when the window closes or an attempt is unreachable at once.
        - With retry_seconds 0 one attempt is made and the policy decides at once on any failure.
        - A window of n seconds with instant refusals makes n attempts, at 0 to n - 1 seconds, and decides at n.
        - No attempt starts after the window has closed, and none is given longer than what is left of it.
        - The first attempt is excepted and gets the full request seconds.
    """
    started, first = read_clock(), True
    while True:
        left = retry_seconds - ( read_clock() - started )
        outcome, answer = attempt( REQUEST_SECONDS if first else min( REQUEST_SECONDS, left ) )
        first = False
        kind = classify_attempt( outcome )
        if kind == ANSWERED: return "gate", answer, None
        left = retry_seconds - ( read_clock() - started )
        if kind == RETRY and left > RETRY_INTERVAL_SECONDS:
            sleep( RETRY_INTERVAL_SECONDS )
            continue
        if kind == RETRY and left > 0: sleep( left )                     # the window is waited out, with no attempt at its last instant
        return "policy", decision, int( round( ( read_clock() - started ) * 1000 ) )


def build_unreachable_line( decision, waited_ms, at ):
    """
    Build the line the shim keeps: the `gate.unreachable` fields and the decision's time.

    Ensures:
        - Returns a dict of `decision`, `waited_ms` and `at`.
    """
    return { "decision": decision, "waited_ms": waited_ms, "at": at }


def read_kept_lines( folder ):
    """
    Return a persona's kept lines, oldest first.

    Ensures:
        - A missing file gives no lines.
        - An unreadable line is skipped.
    """
    lines = []
    try:
        with open( os.path.join( folder, KEPT_LINES_FILE ), encoding="utf-8" ) as file:
            for text in file:
                try: line = json.loads( text )
                except ValueError: continue
                if isinstance( line, dict ): lines.append( line )
    except OSError: pass
    return lines


def keep_line( folder, line ):
    """
    Append one unreachable line to the persona's file.

    Ensures:
        - The line is written as one sorted-key JSON line at the end of the file.
    """
    with open( os.path.join( folder, KEPT_LINES_FILE ), "a", encoding="utf-8" ) as file:
        file.write( json.dumps( line, sort_keys=True ) + "\n" )


def settle_kept_lines( folder, source ):
    """
    After a request that carried the kept lines, empty the file when the gate answered.

    Ensures:
        - Removes the file when `source` is "gate".
        - Keeps it otherwise.
    """
    if source != "gate": return
    try: os.remove( os.path.join( folder, KEPT_LINES_FILE ) )
    except OSError: pass


def build_verdict( allow, reason=None ):
    """
    Build the one object the shim prints, as text.

    Ensures:
        - An allow is `{"decision": "allow", "allow_tool": true}`.
        - A refusal is `{"decision": "deny", "reason": R, "allow_tool": false, "deny_reason": R}`, R never empty.
        - Never an empty object, which the engine refuses with no reason a persona can read.
    """
    if allow: return json.dumps( { "decision": "allow", "allow_tool": True } )
    text = reason if isinstance( reason, str ) and reason.strip() else NO_REASON_GIVEN
    return json.dumps( { "decision": "deny", "reason": text, "allow_tool": False, "deny_reason": text }, ensure_ascii=False )


def build_policy_verdict( decision ):
    """
    Build the verdict for when the kernel gave none.

    Ensures:
        - Returns an allow only when the decision is exactly "allow".
        - Returns a refusal with the unreachable reason otherwise.
    """
    return build_verdict( True ) if decision == ALLOW else build_verdict( False, UNREACHABLE_REASON )


def build_client_header( environment ):
    """
    Build the `Lupin-Client` header value, `shim/<build> api=<n>`.

    Ensures:
        - A missing build is sent as `unknown`.
        - A missing or non-numeric contract number leaves the `api=` part out.
    """
    build, contract = environment.get( BUILD_VARIABLE ) or "unknown", environment.get( CONTRACT_VARIABLE, "" )
    return f"shim/{build} api={contract}" if contract.isdigit() else f"shim/{build}"


def build_request( payload, environment, kept_lines ):
    """
    Return ( headers, body ) for `POST /gate`.

    Ensures:
        - The body is `{ persona_id, engine, payload }`, the payload as the engine gave it.
        - The body carries `unreachable` when lines are kept.
        - The persona's name is in the header `Lupin-Persona-Id` as well as in the body.
    """
    persona_id = environment[ PERSONA_VARIABLE ]
    body = { "persona_id": persona_id, "engine": environment[ ENGINE_VARIABLE ], "payload": payload }
    if kept_lines: body[ "unreachable" ] = kept_lines
    headers = { "Content-Type": "application/json", "Lupin-Client": build_client_header( environment ), "Lupin-Persona-Id": persona_id }
    return headers, body


def read_gate_answer( answer ):
    """
    Return ( allow, reason ) from the gate's reply.

    Ensures:
        - Returns None when the reply is not a verdict, meaning it has no boolean `allow`.
    """
    if not isinstance( answer, dict ) or not isinstance( answer.get( "allow" ), bool ): return None
    return answer[ "allow" ], answer.get( "reason" )


def find_state_folder( environment, home ):
    """
    Find the persona's own state folder, where the unreachable line is kept.

    Ensures:
        - Returns the path under `home` named for the persona.
    """
    return os.path.join( home, STATE_FOLDER, environment[ PERSONA_VARIABLE ] )


def run( standard_input, environment, home, send, read_clock, sleep, read_time, arm_deadline=lambda seconds: None ):
    """
    Run the shim's whole body inside one handler and return the text to print.

    Requires:
        - send( headers, body, seconds ) returns ( outcome, answer ) as `classify_attempt` takes it.
        - arm_deadline( seconds ) makes DeadlineReached be raised in this call that many seconds from now.
        - read_time() returns the time written on a kept line, or None when it cannot be made.

    Ensures:
        - Always returns one verdict, never an empty object and never nothing, whatever fails or is raised.
        - A missing or unreadable policy variable refuses after no wait.
        - A 200 whose body is not a verdict is the kernel unreachable with no further wait.
        - When the policy decides, one line is kept for the next answered call.
        - When the gate answers, the kept lines it carried are emptied.
        - The shim's own deadline, 3 seconds inside the engine's limit, ends any wait with the policy's verdict.
    """
    decision = DENY
    try:
        retry_seconds, decision = read_policy( environment )
        arm_deadline( get_shim_deadline( retry_seconds ) )
        payload = json.loads( standard_input )
        folder  = find_state_folder( environment, home )
        headers, body = build_request( payload, environment, read_kept_lines( folder ) )

        def attempt( seconds ):
            """Make one request and report a 200 that is no verdict as a failure."""
            outcome, answer = send( headers, body, seconds )
            if outcome == 200 and read_gate_answer( answer ) is None: return "not_a_verdict", None
            return outcome, answer

        started = read_clock()
        try:
            source, answer, waited_ms = await_answer( attempt, retry_seconds, decision, read_clock, sleep )
        except DeadlineReached:
            source, answer, waited_ms = "policy", decision, int( round( ( read_clock() - started ) * 1000 ) )
        if source == "gate":
            settle_kept_lines( folder, source )
            return build_verdict( *read_gate_answer( answer ) )
        try: keep_line( folder, build_unreachable_line( decision, waited_ms, read_time() ) )
        except Exception: pass                                         # a line that cannot be kept changes no verdict
        return build_policy_verdict( decision )
    except BaseException:                                              # the deadline outside the wait, a broken payload, a missing variable, anything
        return build_policy_verdict( decision )


def import_kernel_clock():      # pragma: no cover - the live boundary; `read_application_time` is tested with a stand-in and with the kernel's own
    """
    Import the kernel's clock, here and nowhere else in the shim.

    Ensures:
        - The folder that holds the package is found from the shim's own path and added to the path last.
        - Returns the kernel's ( format_time, get_zone ).
    """
    folder = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
    if folder not in sys.path: sys.path.append( folder )
    from uhw_kernel.kernel_clock import format_time, get_zone
    return format_time, get_zone


def read_application_time( environment, import_clock=import_kernel_clock, read_seconds=time.time ):
    """
    Give the time written on a kept line.

    Requires:
        - import_clock() returns the kernel's ( format_time, get_zone ).

    Ensures:
        - Returns local time in `app timezone` with its offset, as the kernel writes it.
        - Returns None when the launch's variable is absent or names no zone, or the import fails; never the host's zone.
        - The kernel's clock is imported inside this call, so a tool call that keeps no line never pays for it.

    Raises:
        - nothing
    """
    try:
        format_time, get_zone = import_clock()
        return format_time( read_seconds(), get_zone( { ZONE_SETTING: environment.get( ZONE_VARIABLE ) } ) )
    except Exception:
        return None


def answer_self_test():
    """
    Give what `--self-test` prints.

    Ensures:
        - Returns the JSON text of the self-test answer, which the launch expects exactly.
    """
    return json.dumps( SELF_TEST_ANSWER )


def is_self_test_answer( exit_code, standard_output ):
    """
    Kernel side, at the launch: say whether the shim file runs.

    Ensures:
        - Returns True only for exit code 0 and the self-test answer alone on standard output.
        - Returns False for anything that is not JSON.
    """
    try: return exit_code == 0 and json.loads( standard_output ) == SELF_TEST_ANSWER
    except ( ValueError, TypeError ): return False


def send_over_socket( socket_path, headers, body, seconds ):       # pragma: no cover - the live boundary; `run` is tested with a stand-in
    """
    Send one `POST /gate` over the kernel's Unix socket.

    Ensures:
        - Returns ( status, parsed answer ) on a reply.
        - Returns the missing-socket word for no socket file and the refused-connection word for no listener.
        - Returns "failed" for any other error, and "not_json" for a 200 whose body is not JSON.
    """
    import http.client, socket
    class Connection( http.client.HTTPConnection ):
        """An HTTP connection over a Unix socket."""
        def connect( self ):
            """Open the Unix socket with the request's time limit."""
            self.sock = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM ); self.sock.settimeout( seconds ); self.sock.connect( socket_path )
    try:
        connection = Connection( "localhost", timeout=seconds )
        connection.request( "POST", "/gate", json.dumps( body ), headers )
        response = connection.getresponse()
        text = response.read()
    except FileNotFoundError:      return MISSING_SOCKET, None
    except ConnectionRefusedError: return REFUSED_CONNECTION, None
    except Exception:              return "failed", None
    try: return response.status, json.loads( text )
    except ValueError: return ( response.status if response.status != 200 else "not_json" ), None


def main( arguments, environment, standard_input, write ):      # pragma: no cover - the live boundary
    """
    Print one line and return 0, always.

    Ensures:
        - With `--self-test`, prints the self-test answer.
        - Otherwise prints the verdict of `run`, or the refusal when anything fails.
    """
    text = None
    try:
        if SELF_TEST_ARGUMENT in arguments: text = answer_self_test()
        else:
            import signal
            def raise_deadline( *_ ):
                """Raise the deadline in the handler when the alarm fires."""
                raise DeadlineReached()
            def arm( seconds ):
                """Set the alarm that ends the shim's wait."""
                signal.signal( signal.SIGALRM, raise_deadline ); signal.setitimer( signal.ITIMER_REAL, max( seconds, 0.001 ) )
            send = lambda headers, body, seconds: send_over_socket( environment.get( SOCKET_VARIABLE, "" ), headers, body, seconds )
            text = run( standard_input.read(), environment, os.path.expanduser( "~" ), send, time.monotonic, time.sleep,
                        lambda: read_application_time( environment ), arm )
    except BaseException: pass
    write( ( text or build_policy_verdict( DENY ) ) + "\n" )
    return 0


if __name__ == "__main__":      # pragma: no cover
    sys.exit( main( sys.argv[ 1: ], os.environ, sys.stdin, sys.stdout.write ) )
