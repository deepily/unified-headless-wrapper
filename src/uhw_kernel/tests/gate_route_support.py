"""
Shared harness for the acceptance tests of `POST /gate`.

It builds the control API over a real registry, as `test_api.Harness` does. The harness holds a persona row and a stand-in session that carries the engine's version.
Its persona log writer returns a future for each record, as `PersonaHost.write_persona_record` does.
A test holds a future to prove that a refusal waits for its record and an allow does not.
The plan fixes meaning, not names; the guesses are listed at the top of each test file.
"""
import asyncio
import re
from pathlib import Path
from types import SimpleNamespace

from uhw_kernel.control_api import API_MINIMUM, PeerAddress
from uhw_kernel.tests.test_api import Harness

PERSONA_ID     = "a1b2c3d4"
SHIM_CLIENT    = "shim/0.0.1 api=1"
CALL_ID_FORM   = re.compile( r"^g-[0-9a-f]{12}$" )
ENGINE_VERSION = "1.5.27"
SCOPE_TEXT     = "0::/user.slice/lupin-persona-{persona_id}.scope\n"
DURABLE_KINDS  = ( "gate.deny", "gate.ask" )


def build_real_rules():
    """
    Build the real rule list as the start does, or an empty one before the rules exist.

    Ensures:
        - returns `gate_rules.build_rules` over the harness's home, key file, address and socket; `()` on an ImportError, so the route's own tests still run.
    """
    try:
        from uhw_kernel import gate_rules
    except ImportError:
        return ()
    return gate_rules.build_rules( str( Path.home() ), "~/.lupin/notification-api.key", "http://localhost:7999", "/home/persona/.lupin/kernel/kernel.sock", API_MINIMUM )


def build_real_settlement( harness ):
    """
    Build the real settlement of the gate's side effects, or None before it exists.

    Ensures:
        - returns `gate_settlement.build_settle_gate` over the vetted-engines file in the home folder, the harness's kernel writer, its card recorder and its re-spin.
        - the card recorder is looked up when a card is posted, so a test may replace `services.post_card`.
    """
    try:
        from uhw_kernel import gate_settlement
    except ImportError:
        return None
    vetted_path = str( Path.home() / ".lupin" / "kernel" / "engines" / "vetted-engines.json" )
    return gate_settlement.build_settle_gate( vetted_path, harness.write_kernel, lambda *arguments, **keywords: harness.services.post_card( *arguments, **keywords ), harness.begin_respin )


def build_headers( persona_id=PERSONA_ID, client=SHIM_CLIENT ):
    """
    Build the headers the shim sends.

    Ensures:
        - returns `Lupin-Persona-Id` and `Lupin-Client`; the persona header is left out when `persona_id` is None.
    """
    headers = { "Lupin-Client": client }
    if persona_id is not None: headers[ "Lupin-Persona-Id" ] = persona_id
    return headers


def build_payload( tool="run_command", arguments=None, conversation="c-1", root="c-1", parent=None, step=3, call_id="toolu_01" ):
    """
    Build the payload the engine's hook sends for one tool call.

    Ensures:
        - returns the AGY keys, with `parentConversationId` added only when `parent` is given (Jetski).
    """
    payload = { "conversationId": conversation, "rootConversationId": root, "stepIdx": step, "modelName": "fable-5.2-high",
                "hookEventName": "PreToolUse", "toolCall": { "id": call_id, "name": tool, "args": arguments or {} } }
    if parent is not None: payload[ "parentConversationId" ] = parent
    return payload


def build_shell_payload( command, **keywords ):
    """Return the payload of a `run_command` call with one command line."""
    return build_payload( "run_command", { "CommandLine": command }, **keywords )


def build_body( payload, persona_id=PERSONA_ID, engine="agy", **extra ):
    """Return the body of `POST /gate`; `extra` adds fields such as `unreachable`."""
    return { "persona_id": persona_id, "engine": engine, "payload": payload, **extra }


class GateHarness( Harness ):
    """
    The API harness with one persona row, a stand-in session and the route's recorders.

    The guesses are names the plan does not fix.
    - `services.post_card` is the writer the unknown-tool notice goes through, as `PersonaHost.post_card` is called.
    - `host_class` is the harness's own word; `production` sets `services.every_safeguard_required`, the field the route reads.
    - `services.gate_rules` is the real rule list, from `gate_rules.build_rules`.
    - `services.lupin_url`, `services.lupin_key_file` and `services.kernel_socket` are what the credential rules read.
      They are the values of `kernel lupin url`, `kernel lupin key file` and the kernel's own socket.
    - The tests set `HOME`, so that the vetted-engines file lands in a temporary folder.
    """

    def __init__( self, tmp_path, role="implementer", engine="agy", state="ready", host_can_scope=False, host_class="development", engine_version=ENGINE_VERSION, **row_changes ):
        """
        Build the harness with its row, session and recorders.

        Ensures:
            - the row `PERSONA_ID` exists in the registry with the given role and engine and is idle.
            - `sessions[ PERSONA_ID ]` carries `identity.engine_version`.
            - `held` lists the futures of durable records, `cards` the cards handed to `post_card`.
        """
        super().__init__( tmp_path, state=state )
        self.services.host_can_scope           = host_can_scope
        self.services.every_safeguard_required = host_class == "production"
        self.services.gate_rules               = build_real_rules()
        self.services.settle_gate              = build_real_settlement( self )
        self.held, self.cards, self.hold_durable = [], [], False
        self.services.post_card = lambda card, *, persona_id=None, level=None, word=None: self.cards.append( ( card, persona_id, level, word ) )
        row_changes.setdefault( "client_api", 1 )
        self.services.lupin_url, self.services.lupin_key_file, self.services.kernel_socket = "http://localhost:7999", "~/.lupin/notification-api.key", "/home/persona/.lupin/kernel/kernel.sock"
        self.add_row( PERSONA_ID, role=role, state="idle", **row_changes )
        if engine != "agy": self.registry.update_row( PERSONA_ID, { "engine": engine } )
        self.model_reports = []

        async def report_model( name, source ):
            """
            Record the model name a hook payload reported, as `Session.report_model` takes it.

            Requires:
                - name and source are text.

            Ensures:
                - `model_reports` gains ( name, source ).

            Raises:
                - nothing
            """
            self.model_reports.append( ( name, source ) )
        self.sessions[ PERSONA_ID ] = SimpleNamespace( identity=SimpleNamespace( engine_version=engine_version, persona_id=PERSONA_ID ), report_model=report_model )

    def write_persona( self, persona_id, kind, data ):
        """
        Record a persona record and return a future for its write, as the host's writer does.

        Ensures:
            - the future is held unresolved for a durable kind when `hold_durable` is true, and resolved otherwise.
        """
        super().write_persona( persona_id, kind, data )
        future = asyncio.get_running_loop().create_future()
        if kind in DURABLE_KINDS and self.hold_durable: self.held.append( future )
        else: future.set_result( None )
        return future

    def of_kind( self, prefix="gate." ):
        """
        Return the ( kind, data ) pairs of the persona's records whose kind starts.

        `prefix`, in the order written.
        """
        return [ ( kind, data ) for persona_id, kind, data in self.persona_records if kind.startswith( prefix ) ]

    def kernel_of_kind( self, prefix ):
        """Return the ( kind, data ) pairs of the kernel's records whose kind starts with `prefix`."""
        return [ ( kind, data ) for kind, data in self.kernel_records if kind.startswith( prefix ) ]

    async def post_gate( self, payload, headers=None, peer=None, **body_changes ):
        """
        Post one call to `/gate` and return the response.

        Ensures:
            - the body is `build_body( payload, **body_changes )`; the headers are the shim's for the row's persona unless given.
        """
        async with self.client( headers=build_headers() if headers is None else headers, peer=peer ) as client:
            return await client.post( "/gate", json=build_body( payload, **body_changes ) )


def build_witness( persona_id=PERSONA_ID, process_id=4242 ):
    """Return the peer address of a process whose scope is the persona's."""
    return PeerAddress( "1001", process_id, SCOPE_TEXT.format( persona_id=persona_id ) )


def build_stranger( process_id=4343 ):
    """Return the peer address of a process in no persona's scope."""
    return PeerAddress( "1001", process_id, "0::/user.slice/user-1001.slice/session-3.scope\n" )
