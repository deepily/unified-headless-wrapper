"""
The hook shim: the one file the engine runs as the PreToolUse hook.

It uses the standard library only, and imports nothing of the kernel. It reads one JSON payload on standard input. It asks the kernel's gate over the Unix socket, prints one verdict and exits 0. It holds the functions of two reference modules, `jetski_family_hook.py` and `unreachable_policy.py`, copied into this one file. The kernel imports the shared functions from here, so the shim's limit and its own deadline cannot drift apart.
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
SELF_TEST_ARGUMENT           = "--self-test"
SELF_TEST_ANSWER             = { "self_test": "ok" }
PROBE_ARGUMENT               = "--probe"                              # with the self-test, inside the box: reach the kernel's socket
UNREACHED_ANSWER             = { "self_test": "unreachable" }
NO_REASON_GIVEN              = "refused by the kernel's tool gate, which gave no reason; ask your manager"
STATE_FOLDER                 = os.path.join( ".lupin", "kernel", "personas" )


class DeadlineReached( Exception ):
    """
    Raised in the handler by the shim's own alarm; the handler prints the policy's verdict.

    Requires:
        - nothing

    Ensures:
        - Carries no state; its type alone says the shim's deadline was reached.

    Raises:
        - nothing
    """


def read_unreachable_decision( setting_value ):
    """
    Kernel side, at the launch: give `LUPIN_GATE_UNREACHABLE`'s value.

    Requires:
        - setting_value is the setting's text, or None when the setting is absent

    Ensures:
        - Returns "allow" only when the setting says exactly `allow`.
        - Every other value, a missing one included, gives "deny".
        - No code compares the host's class: a host allows because its own block of the settings says so.

    Raises:
        - nothing
    """
    return ALLOW if setting_value == ALLOW else DENY


def must_record_at_start( setting_value ):
    """
    Kernel side, at every start: say whether the kernel records an allowing gate.

    Requires:
        - setting_value is the setting's text, or None when the setting is absent

    Ensures:
        - Returns True exactly when `read_unreachable_decision` gives "allow".

    Raises:
        - nothing
    """
    return read_unreachable_decision( setting_value ) == ALLOW


def render_hook_limit( retry_seconds ):
    """
    Kernel side, at the launch: give `hooks.json`'s `timeout`, in seconds.

    Requires:
        - retry_seconds is a whole number of seconds

    Ensures:
        - Returns the retry seconds plus the hook limit margin.

    Raises:
        - TypeError when retry_seconds is not a number
    """
    return retry_seconds + HOOK_LIMIT_MARGIN_SECONDS


def get_shim_deadline( retry_seconds ):
    """
    Give the seconds from the shim's start by which it prints a verdict.

    Requires:
        - retry_seconds is a whole number of seconds

    Ensures:
        - Returns the hook's limit less the deadline margin.

    Raises:
        - TypeError when retry_seconds is not a number
    """
    return render_hook_limit( retry_seconds ) - SHIM_DEADLINE_MARGIN_SECONDS


def read_policy( environment ):
    """
    Read the window and the decision from the spawn's environment.

    Requires:
        - environment maps variable names to text

    Ensures:
        - Returns ( retry_seconds, decision ).
        - A missing or unreadable variable, either one, gives ( 0, "deny" ): refuse after no wait.

    Raises:
        - nothing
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

    Raises:
        - nothing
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

    Raises:
        - whatever `attempt`, `read_clock` or `sleep` raises, including DeadlineReached from the shim's alarm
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

    Requires:
        - decision is "allow" or "deny"; waited_ms is a whole number; at is the line's time as text, or None

    Ensures:
        - Returns a dict of `decision`, `waited_ms` and `at`.

    Raises:
        - nothing
    """
    return { "decision": decision, "waited_ms": waited_ms, "at": at }


def read_kept_lines( folder, name=KEPT_LINES_FILE ):
    """
    Return the kept lines of one file of a persona's state folder, oldest first.

    The kernel's start reads with this too, for the kept file and for every claimed file it finds beside it.

    Requires:
        - folder is the persona's state folder as a path; name is the file's name in it

    Ensures:
        - A missing file gives no lines.
        - An unreadable line is skipped.

    Raises:
        - nothing
    """
    lines = []
    try:
        with open( os.path.join( folder, name ), encoding="utf-8" ) as file:
            for text in file:
                try: line = json.loads( text )
                except ValueError: continue
                if isinstance( line, dict ): lines.append( line )
    except OSError: pass
    return lines


def keep_line( folder, line ):
    """
    Append one unreachable line to the persona's file.

    Requires:
        - folder is the persona's state folder and exists; line is a dict that JSON can write

    Ensures:
        - The line is written as one sorted-key JSON line at the end of the file.

    Raises:
        - OSError when the file cannot be opened or written
        - TypeError when the line is not JSON-serialisable
    """
    with open( os.path.join( folder, KEPT_LINES_FILE ), "a", encoding="utf-8" ) as file:
        file.write( json.dumps( line, sort_keys=True ) + "\n" )


def claim_kept_lines( folder, claim ):
    """
    Claim the persona's kept lines for one shim before they are read.

    Requires:
        - folder is the persona's state folder as a path
        - claim is a word no other running shim of the host uses: the shim's own process number, as text

    Ensures:
        - Returns ( lines, claimed ): the lines oldest first, and the claimed file's name, None when nothing was kept.
        - The kept file is renamed to `gate-unreachable.jsonl.<claim>` in one rename before it is read.
        - Two shims that run at once never carry the same lines.
        - A line another shim keeps meanwhile goes into a fresh file that this shim's delete cannot touch.
        - A claimed file of the same name, left by a killed process that had this number, is first put back into the kept file.

    Raises:
        - nothing
    """
    claimed = f"{KEPT_LINES_FILE}.{claim}"
    try:
        if os.path.exists( os.path.join( folder, claimed ) ): settle_kept_lines( folder, "policy", claimed )
        os.rename( os.path.join( folder, KEPT_LINES_FILE ), os.path.join( folder, claimed ) )
    except OSError:
        return [], None
    return read_kept_lines( folder, claimed ), claimed


def settle_kept_lines( folder, source, claimed ):
    """
    Settle the claimed lines after their request: delete them, or put them back.

    The lines are deleted when the gate answered, and put back otherwise.

    Requires:
        - folder is the persona's state folder as a path; source is "gate" or "policy"
        - claimed is the claimed file's name, or None when nothing was claimed

    Ensures:
        - With nothing claimed, nothing is done.
        - Put back, the claimed lines precede any line kept after this call; a line another shim kept meanwhile precedes them.
        - The claimed file is deleted in both cases.

    Raises:
        - nothing
    """
    if claimed is None: return
    try:
        if source != "gate":
            for line in read_kept_lines( folder, claimed ): keep_line( folder, line )
        os.remove( os.path.join( folder, claimed ) )
    except OSError: pass


def find_claimed_files( folder ):
    """
    Kernel side, at a start: give the claimed files of a persona's state folder, sorted.

    Requires:
        - folder is the persona's state folder as a path

    Ensures:
        - Returns the names beginning `gate-unreachable.jsonl.`, and none when the folder is missing.
        - The start reads each with `read_kept_lines`, writes one record for each line and deletes the file.
        - A shim still running when the kernel reads its claimed file may hand the same lines over again.
        - A duplicate is accepted; a lost line is not.

    Raises:
        - nothing
    """
    try: return sorted( name for name in os.listdir( folder ) if name.startswith( KEPT_LINES_FILE + "." ) )
    except OSError: return []


def build_verdict( allow, reason=None ):
    """
    Build the one object the shim prints, as text.

    Requires:
        - allow is a boolean; reason is text or None

    Ensures:
        - An allow is `{"decision": "allow", "allow_tool": true}`.
        - A refusal is `{"decision": "deny", "reason": R, "allow_tool": false, "deny_reason": R}`, R never empty.
        - Never an empty object, which the engine refuses with no reason a persona can read.

    Raises:
        - nothing
    """
    if allow: return json.dumps( { "decision": "allow", "allow_tool": True } )
    text = reason if isinstance( reason, str ) and reason.strip() else NO_REASON_GIVEN
    return json.dumps( { "decision": "deny", "reason": text, "allow_tool": False, "deny_reason": text }, ensure_ascii=False )


def build_policy_verdict( decision ):
    """
    Build the verdict for when the kernel gave none.

    Requires:
        - decision is the text of the decision, "allow" or "deny"

    Ensures:
        - Returns an allow only when the decision is exactly "allow".
        - Returns a refusal with the unreachable reason otherwise.

    Raises:
        - nothing
    """
    return build_verdict( True ) if decision == ALLOW else build_verdict( False, UNREACHABLE_REASON )


def build_client_header( environment ):
    """
    Build the `Lupin-Client` header value, `shim/<build> api=<n>`.

    Requires:
        - environment maps variable names to text

    Ensures:
        - A missing build is sent as `unknown`.
        - A missing or non-numeric contract number leaves the `api=` part out.

    Raises:
        - nothing
    """
    build, contract = environment.get( BUILD_VARIABLE ) or "unknown", environment.get( CONTRACT_VARIABLE, "" )
    return f"shim/{build} api={contract}" if contract.isdigit() else f"shim/{build}"


def build_request( payload, environment, kept_lines ):
    """
    Return ( headers, body ) for `POST /gate`.

    Requires:
        - payload is the engine's parsed JSON
        - environment holds `LUPIN_PERSONA_ID` and `LUPIN_ENGINE`
        - kept_lines is a list of dicts, possibly empty

    Ensures:
        - The body is `{ persona_id, engine, payload }`, the payload as the engine gave it.
        - The body carries `unreachable` when lines are kept.
        - The persona's name is in the header `Lupin-Persona-Id` as well as in the body.

    Raises:
        - KeyError when `LUPIN_PERSONA_ID` or `LUPIN_ENGINE` is missing from the environment
    """
    persona_id = environment[ PERSONA_VARIABLE ]
    body = { "persona_id": persona_id, "engine": environment[ ENGINE_VARIABLE ], "payload": payload }
    if kept_lines: body[ "unreachable" ] = kept_lines
    headers = { "Content-Type": "application/json", "Lupin-Client": build_client_header( environment ), "Lupin-Persona-Id": persona_id }
    return headers, body


def read_gate_answer( answer ):
    """
    Return ( allow, reason ) from the gate's reply.

    Requires:
        - answer is the gate's parsed JSON reply, or anything else a failed request left

    Ensures:
        - Returns None when the reply is not a verdict, meaning it has no boolean `allow`.

    Raises:
        - nothing
    """
    if not isinstance( answer, dict ) or not isinstance( answer.get( "allow" ), bool ): return None
    return answer[ "allow" ], answer.get( "reason" )


def build_state_folder( home, persona_id ):
    """
    Build the path of a persona's state folder, for the shim and the kernel.

    Requires:
        - home is the user's home folder as a path
        - persona_id is a persona's id

    Ensures:
        - Returns the folder's path, which may not exist.

    Raises:
        - nothing
    """
    return os.path.join( home, STATE_FOLDER, persona_id )


def find_state_folder( environment, home ):
    """
    Find the persona's own state folder, where the unreachable line is kept.

    Requires:
        - environment holds `LUPIN_PERSONA_ID`
        - home is the user's home folder as a path

    Ensures:
        - Returns the path under `home` named for the persona.

    Raises:
        - KeyError when `LUPIN_PERSONA_ID` is missing from the environment
    """
    return build_state_folder( home, environment[ PERSONA_VARIABLE ] )


def run( standard_input, environment, home, send, read_clock, sleep, read_time, arm_deadline=lambda seconds: None, disarm_deadline=lambda: None, claim=None ):
    """
    Run the shim's whole body inside one handler and return the text to print.

    Requires:
        - send( headers, body, seconds ) returns ( outcome, answer ) as `classify_attempt` takes it.
        - arm_deadline( seconds ) makes DeadlineReached be raised in this call that many seconds from now.
        - disarm_deadline() switches that deadline off, so none is pending afterwards.
        - read_time() returns the time written on a kept line, or None when it cannot be made.
        - claim is the word the kept file is claimed under, the shim's process number as text when None.

    Ensures:
        - Always returns one verdict, never an empty object and never nothing, whatever fails or is raised.
        - The deadline is switched off on every path, before the text is returned.
        - A failure before the policy is read is a refusal, whatever the host is set to.
        - A missing or unreadable policy variable refuses after no wait.
        - A 200 whose body is not a verdict is the kernel unreachable with no further wait.
        - The kept file is claimed by rename before it is read; the claimed lines are deleted on a 200 and put back on any failure.
        - When the policy decides, one line is kept for the next answered call.
        - The shim's own deadline, 3 seconds inside the engine's limit, ends any wait with the policy's verdict.

    Raises:
        - nothing
    """
    decision, folder, claimed = DENY, None, None
    try:
        try:
            retry_seconds, decision = read_policy( environment )
            arm_deadline( get_shim_deadline( retry_seconds ) )
            payload = json.loads( standard_input )
            folder  = find_state_folder( environment, home )
            kept_lines, claimed = claim_kept_lines( folder, str( os.getpid() ) if claim is None else claim )
            headers, body = build_request( payload, environment, kept_lines )

            def attempt( seconds ):
                """
                Make one request and report a 200 that is no verdict as a failure.

                Requires:
                    - seconds is the time the request may take.

                Ensures:
                    - Returns ( outcome, answer ) as `send` gave them.
                    - Returns ( "not_a_verdict", None ) for a 200 whose body has no boolean `allow`.

                Raises:
                    - whatever `send` raises, including DeadlineReached from the shim's alarm
                """
                outcome, answer = send( headers, body, seconds )
                if outcome == 200 and read_gate_answer( answer ) is None: return "not_a_verdict", None
                return outcome, answer

            started = read_clock()
            try:
                source, answer, waited_ms = await_answer( attempt, retry_seconds, decision, read_clock, sleep )
            except DeadlineReached:
                source, answer, waited_ms = "policy", decision, int( round( ( read_clock() - started ) * 1000 ) )
            verdict = build_verdict( *read_gate_answer( answer ) ) if source == "gate" else build_policy_verdict( decision )
            settle_kept_lines( folder, source, claimed )
            claimed = None
            if source == "gate": return verdict
            try: keep_line( folder, build_unreachable_line( decision, waited_ms, read_time() ) )
            except Exception: pass                                     # a line that cannot be kept changes no verdict
            return verdict
        except BaseException:                                          # the deadline outside the wait, a broken payload, a missing variable, anything
            settle_kept_lines( folder, "policy", claimed )
            return build_policy_verdict( decision )
    finally:
        try: disarm_deadline()
        except BaseException: pass                                     # a deadline that falls at this very line is caught here and the verdict stands


def read_application_time( environment, read_seconds=time.time ):
    """
    Give the time written on a kept line, made here from the standard library.

    Requires:
        - environment maps variable names to text; read_seconds() returns seconds since the epoch.

    Ensures:
        - Returns local time in `app timezone` with its offset to the second, as the kernel writes it.
        - Returns None when the launch's variable is absent, blank or names no zone; never the host's zone.
        - `datetime` and `zoneinfo` are imported inside this call, so a tool call that keeps no line never pays for them.

    Raises:
        - nothing
    """
    try:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        name = environment.get( ZONE_VARIABLE )
        if not isinstance( name, str ) or not name.strip(): return None
        return datetime.fromtimestamp( read_seconds(), ZoneInfo( name.strip() ) ).isoformat( timespec="seconds" )
    except Exception:
        return None


def answer_self_test():
    """
    Give what `--self-test` prints.

    Requires:
        - nothing

    Ensures:
        - Returns the JSON text of the self-test answer, which the launch expects exactly.

    Raises:
        - nothing
    """
    return json.dumps( SELF_TEST_ANSWER )


def is_self_test_answer( exit_code, standard_output ):
    """
    Kernel side, at the launch: say whether the shim file runs.

    Requires:
        - exit_code is the process's exit status; standard_output is its output as text

    Ensures:
        - Returns True only for exit code 0 and the self-test answer alone on standard output.
        - Returns False for anything that is not JSON.

    Raises:
        - nothing
    """
    try: return exit_code == 0 and json.loads( standard_output ) == SELF_TEST_ANSWER
    except ( ValueError, TypeError ): return False


def send_over_socket( socket_path, headers, body, seconds, method="POST", path="/gate" ):       # pragma: no cover - the live boundary; `run` is tested with a stand-in
    """
    Send one request on the kernel's Unix socket: `POST /gate`, or the probe's `GET /health`.

    Requires:
        - socket_path is the kernel's Unix socket as a path
        - headers is a dict of text; body is a dict that JSON can write, or None for no body
        - seconds is the time the request may take

    Ensures:
        - Returns ( status, parsed answer ) on a reply.
        - Returns the missing-socket word for no socket file and the refused-connection word for no listener.
        - Returns "failed" for any other error, and "not_json" for a 200 whose body is not JSON.

    Raises:
        - nothing
    """
    import http.client, socket
    class Connection( http.client.HTTPConnection ):
        """
        An HTTP connection over a Unix socket.

        Requires:
            - the enclosing call's `socket_path` names a Unix socket.

        Ensures:
            - Connects to that socket, not to a host and port.

        Raises:
            - nothing
        """
        def connect( self ):
            """
            Open the Unix socket with the request's time limit.

            Requires:
                - the enclosing call's `socket_path` and `seconds` are set.

            Ensures:
                - `self.sock` is a connected Unix stream socket whose time limit is `seconds`.

            Raises:
                - FileNotFoundError when the socket file is missing
                - ConnectionRefusedError when no process listens on it
                - OSError for any other failure to connect
            """
            self.sock = socket.socket( socket.AF_UNIX, socket.SOCK_STREAM ); self.sock.settimeout( seconds ); self.sock.connect( socket_path )
    try:
        connection = Connection( "localhost", timeout=seconds )
        connection.request( method, path, None if body is None else json.dumps( body ), headers )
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

    Requires:
        - arguments is the list of command words after the file; environment maps variable names to text
        - standard_input has `read()`; write( text ) writes to standard output

    Ensures:
        - With `--self-test`, prints the self-test answer; with `--probe` too, only when the kernel's socket answers `GET /health`.
        - Otherwise prints the verdict of `run`, or the refusal when anything fails.

    Raises:
        - nothing
    """
    text = None
    try:
        if SELF_TEST_ARGUMENT in arguments:
            text = answer_self_test()
            if PROBE_ARGUMENT in arguments:
                status, _ = send_over_socket( environment.get( SOCKET_VARIABLE, "" ), {}, None, REQUEST_SECONDS, "GET", "/health" )
                if status != 200: text = json.dumps( UNREACHED_ANSWER )
        else:
            import signal
            def raise_deadline( *_ ):
                """
                Raise the deadline in the handler when the alarm fires.

                Requires:
                    - the arguments are the signal's number and frame, which this ignores.

                Ensures:
                    - Never returns.

                Raises:
                    - DeadlineReached always
                """
                raise DeadlineReached()
            def arm( seconds ):
                """
                Set the alarm that ends the shim's wait.

                Requires:
                    - seconds is the time from now at which the alarm fires.

                Ensures:
                    - SIGALRM raises DeadlineReached in this call's thread after `seconds`, at least a millisecond from now.

                Raises:
                    - nothing
                """
                signal.signal( signal.SIGALRM, raise_deadline ); signal.setitimer( signal.ITIMER_REAL, max( seconds, 0.001 ) )
            def disarm():
                """
                Switch the shim's alarm off.

                Requires:
                    - nothing

                Ensures:
                    - No alarm is pending afterwards.

                Raises:
                    - nothing
                """
                signal.setitimer( signal.ITIMER_REAL, 0 )
            send = lambda headers, body, seconds: send_over_socket( environment.get( SOCKET_VARIABLE, "" ), headers, body, seconds )
            text = run( standard_input.read(), environment, os.path.expanduser( "~" ), send, time.monotonic, time.sleep,
                        lambda: read_application_time( environment ), arm, disarm )
    except BaseException: pass
    write( ( text or build_policy_verdict( DENY ) ) + "\n" )
    return 0


if __name__ == "__main__":      # pragma: no cover
    sys.exit( main( sys.argv[ 1: ], os.environ, sys.stdin, sys.stdout.write ) )
