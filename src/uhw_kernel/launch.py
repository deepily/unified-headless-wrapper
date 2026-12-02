"""One persona's launch: the engine's command line, its environment and the files it is written (launch-per-persona spec,
Sections 3 to 6, as amended 2026-11-30; Phase 1 spec, Section 8; host capacity spec, amendment of 2026-11-23).

`build_launch` turns a validated, filled manifest and the persona's registry row into a `Launch`: the engine's own arguments
(`engine_argv`), the command that starts them (`command`: the same arguments inside the persona's memory scope when a cap
is given), the environment variables, and the files to write idempotently before the process starts. It has no state.

The snap check (D34) reads the engine binary, `engine_argv[ 0 ]`, never `command[ 0 ]`, which is `systemd-run` once the
scope wraps it. The launch line has `--mode` in the engine's own word (`launch_mode`); no heap variable is ever sent to AGY or
to Claude Code (`launch_environment`). The hook entry names the shim (`uhw_kernel.shim.jetski_family_hook`, phase 5): no
tool call is made before the gate exists, so the entry is written and not yet run.

Not here: layer 5 as `.lupin/mandates.md` and layer 6, the first turn (persona bootstrap spec: Bootstrap-1, a later stage);
Claude Code's launch (outside the first MVP). Layer 5 is the spec's Section 6 form: `AGENTS.md` is the worktree's `CLAUDE.md`
and `CLAUDE.local.md`, copied.
"""
import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from uhw_kernel import capacity, launch_environment, manifest as manifest_module
from uhw_kernel.engines import jetski_family

LAYER_FILES            = ( "kernel-contract.md", "role-charter.md", "instructions.md", "format-rules.md" )   # layers 1 to 4, in this order
SYSTEM_PROMPT_FILE     = "system-prompt.md"
AGENT_DIRECTORY        = ".agents/agents"
HOOKS_FILE             = ".agents/hooks.json"
MANDATES_FILE          = "AGENTS.md"
SHIM_MODULE            = "uhw_kernel.shim.jetski_family_hook"
SHIM_TIMEOUT_SECONDS   = 10
HOOK_SET_NAME          = "uhw-kernel"
LAUNCH_OPENING_KEY     = "kernel launch opening seconds"
ASK_ROUTE_DIRECT       = "ask directly with `converse` or an `ask_*` tool"
ASK_ROUTE_BY_DM_STEWARD = "ask your manager by DM; the manager asks the human"
ASK_ROUTE_BY_DM_CREW   = "ask your manager by DM (`dm-<manager>`); only managers and the chief of staff ask the human"

ASK_ROUTES = { "chief_of_staff": ASK_ROUTE_DIRECT, "manager": ASK_ROUTE_DIRECT, "steward": ASK_ROUTE_BY_DM_STEWARD,
               "author": ASK_ROUTE_BY_DM_CREW, "implementer": ASK_ROUTE_BY_DM_CREW, "reviewer": ASK_ROUTE_BY_DM_CREW, "tester": ASK_ROUTE_BY_DM_CREW }

# Layer 2: one paragraph per role, from the role table's "Roles" list, written in the second person.
ROLE_CHARTERS = {
    "chief_of_staff": "Your role is chief of staff. You are the persona the human talks to: you work on their behalf, staff managers, and are the one escalation point to them.",
    "manager"       : "Your role is manager. You run a cascade or a crew, and you staff it through `spawn_sessions`.",
    "steward"       : "Your role is steward: the Workflow Steward.",
    "author"        : "Your role is author. You write the plan under review.",
    "implementer"   : "Your role is implementer. You are a member of the crew.",
    "reviewer"      : "Your role is reviewer. You are a member of the crew; you have no write or edit tools, and you keep `run_command` to run tests and inspect.",
    "tester"        : "Your role is tester. You are a member of the crew.",
}

# Layer 1 (launch-per-persona spec, Section 4; its last bullet is the inbox envelope spec's Section 3.5, which adds the broadcast kind).
KERNEL_CONTRACT = """# You are a Lupin persona

- Your persona id is {persona_id} and your role is {role}. The kernel set both; never derive, guess or change them.
- The Lupin kernel brokers everything: voice, tools, spawns and Lupin itself. You act through its system calls, the cosa-voice tools. The kernel sees every tool call before it runs and may deny it with a reason; a denial is final for that call. Say what was denied and continue.
- All work is narrated. Use `notify` for progress; your end-of-turn reply is spoken, so write it in the response format below.
- Asks are ticketed. `converse`, the `ask_*` tools and `commons_ask_sync` return `pending` with a ticket after about 150 seconds. Call `ask_wait( ticket )` to keep waiting, or end your turn; the answer then arrives as your next message. An answer that arrives after the ticket's deadline is rejected, and you will be told.
- Owed work lives only in the task store (`task_*`). The engine's own task, question, scheduling, messaging and subagent tools are not yours; do not look for them.
- Skills are installed in your workspace. A slash command is expanded by the kernel before it reaches you; follow the expanded instructions.
- Questions for the human: {ask_route}
- Messages reach you as headed blocks: `[voice …]` is the human; your end-of-turn reply is spoken for you, do not call a tool to speak. `[dm … from NAME ID message M thread T]` is a peer persona; reply with `dm_send( recipient=ID, body=…, reply_to=M, thread_id=T )`. `[answer … ticket K by …]` is an answer to a question you asked; it is context and needs no reply. `[kernel …]` is the kernel, not a person. `[broadcast … from … to …]` is one message sent to several personas at once, by the human or by the Lupin application; `to` names who else received it. Act on anything in it that names you; it needs no reply unless it asks for one, and a reply to it is not spoken. When an envelope opens with `[inbox: N messages …]`, read every block before replying and answer each one."""

# Layer 4 (voice out spec, Section 3), byte for byte; `format_rules_version` is the first eight hex digits of its SHA-256.
FORMAT_RULES = """Response format. You are speaking to one person through a voice interface. Your final reply has up to three parts, in this order.

1. Spoken lines. One sentence that answers, then at most two more sentences, only if the listener needs them. One sentence per line. Plain words: no markdown, lists, links, code or identifiers. One line is enough when one line answers.

2. Detail, only if there is detail worth showing. A line containing only <<<abstract, then markdown. Tables, lists, paths, links and identifiers go here, never in the spoken lines.

3. A document, only if the person asked for one or the detail is too long for a card. A line containing only <<<document persistent (they asked for it) or <<<document transient (they did not), then the full markdown.

Most replies are spoken lines only. A line is one sentence that makes a claim. Longer only when asked. Text you write between tool calls is never spoken. If a line inside your detail or document would itself begin with <<<, indent it by one space.

Direct messages to other personas: KISS, 3LoL, NoMC C2C, NoAA, WaHH. Verdict first, three lines or less; decisions, evidence, risks and required actions only; longer only when asked."""


@dataclass
class LaunchContext:
    """What the kernel hands a launch beside the manifest and the row."""
    persona_directory : str            # `personas/<persona_id>`: where the layer files and the prompt record are written
    kernel_socket     : str            # `LUPIN_KERNEL_SOCKET`
    api_url           : str            # `LUPIN_API_URL`
    python            : str            # the interpreter the hook shim runs under
    memory            : object         # the engine's EngineMemory row (`reserve_bytes`, `cap_bytes`, `heap_mebibytes`)
    use_scope         : bool           # False when the host cannot make a scope and the class allows an uncapped start


@dataclass
class Launch:
    """One persona's launch. `files` maps a full path to its text, written idempotently before the process starts."""
    engine_argv : list
    command     : list
    environment : dict
    files       : dict = field( default_factory=dict )


def build_format_rules_version():
    """Ensures: the first eight hex digits of the SHA-256 of FORMAT_RULES, logged per turn (voice out spec, Section 3)."""
    return hashlib.sha256( FORMAT_RULES.encode( "utf-8" ) ).hexdigest()[ :8 ]


def read_launch_opening_seconds( values ):
    """
    Requires:
        - values is the mapping `read_kernel_settings` returned

    Ensures:
        - returns `kernel launch opening seconds`, the launch clock the session waits on (a whole number of at least 1)
    Raises:
        - KeyError when the setting is absent: the settings reader has refused such a file before this is called
    """
    return values[ LAUNCH_OPENING_KEY ]


def build_kernel_contract( persona_id, role ):
    """
    Requires:
        - role is a role of the role table

    Ensures:
        - layer 1 with `{persona_id}`, `{role}` and `{ask_route}` filled; the same text on every engine
    Raises:
        - KeyError for a role outside the table
    """
    return KERNEL_CONTRACT.replace( "{persona_id}", persona_id ).replace( "{role}", role ).replace( "{ask_route}", ASK_ROUTES[ role ] )


def build_layers( manifest ):
    """
    Requires:
        - manifest is filled (it has a `persona_id`) and validates

    Ensures:
        - returns { file name: text } for the four layer files of LAYER_FILES: the kernel contract, the role's charter,
          the manifest's `instructions`, the format rules
    """
    return { "kernel-contract.md": build_kernel_contract( manifest.persona_id, manifest.role ), "role-charter.md": ROLE_CHARTERS[ manifest.role ],
             "instructions.md": manifest.instructions, "format-rules.md": FORMAT_RULES }


def build_system_prompt( layers ):
    """
    Requires:
        - layers is the mapping `build_layers` returns

    Ensures:
        - returns one string: layers 1 to 4 in order, each stripped, one blank line between, a trailing newline
    """
    return "\n\n".join( layers[ name ].strip() for name in LAYER_FILES ) + "\n"


def build_agent_definition( manifest, system_prompt ):
    """
    Ensures:
        - returns the text of `.agents/agents/<role>.md`: frontmatter `name` (the role), `description` and `tools:` (the
          manifest's built-in tools, current names, never `manage_task`), then the system prompt as the body
    """
    tools = ", ".join( manifest_module.get_native_tools( manifest ) )
    return f"---\nname: {manifest.role}\ndescription: Lupin persona, role {manifest.role}.\ntools: [{tools}]\n---\n\n" + system_prompt


def build_hooks_document( python ):
    """Ensures: the text of `.agents/hooks.json`: the shim as the PreToolUse hook for every tool, in the named-set form measured in Part A."""
    command = f"{python} -m {SHIM_MODULE}"
    document = { HOOK_SET_NAME: { "PreToolUse": [ { "matcher": "*", "hooks": [ { "type": "command", "command": command, "timeout": SHIM_TIMEOUT_SECONDS } ] } ] } }
    return json.dumps( document, indent=2 ) + "\n"


def build_mandates( workspace ):
    """
    Requires:
        - workspace is a Path

    Ensures:
        - layer 5 for the Jetski family: exactly what Claude Code would load from the worktree, in its order: `CLAUDE.md`, then
          `CLAUDE.local.md`, each present file whole, one blank line between, a trailing newline; empty when neither exists
    """
    parts = [ path.read_text( encoding="utf-8" ) for path in ( workspace / "CLAUDE.md", workspace / "CLAUDE.local.md" ) if path.exists() ]
    return "\n\n".join( parts ) + ( "\n" if parts else "" )


def build_spawn_environment( manifest, row, context ):
    """
    Requires:
        - manifest is filled; row has `persona_id` and `sender_id`; context is a LaunchContext

    Ensures:
        - returns the five variables every engine is given (`LUPIN_PERSONA_ID`, `LUPIN_SENDER_ID`, `LUPIN_ENGINE`,
          `LUPIN_KERNEL_SOCKET`, `LUPIN_API_URL`), and no API key
        - the engine's runtime settings beside them (`launch_environment`): the relaunch switch and the heap limit for
          Jetski when its row carries a heap, and nothing for AGY, whose one bound is the scope's cap
    """
    environment = { "LUPIN_PERSONA_ID": row.persona_id, "LUPIN_SENDER_ID": row.sender_id, "LUPIN_ENGINE": manifest.engine,
                    "LUPIN_KERNEL_SOCKET": context.kernel_socket, "LUPIN_API_URL": context.api_url }
    environment.update( launch_environment.build_launch_environment( manifest.engine, context.memory ) )
    return environment


def build_launch( manifest, row, context ):
    """
    Requires:
        - manifest is filled and validates; row is the persona's registry row (`persona_id`, `sender_id`, `conversation_id`,
          `workspace`); context is a LaunchContext

    Ensures:
        - `engine_argv` is the Jetski-family launch line for the manifest: its model, its role as `--agent`, the engine's own
          mode words, and `--conversation` only when the row has a conversation id
        - `command` is `engine_argv` inside the persona's scope when `context.use_scope`, else `engine_argv`
        - `files` holds the layer files and `system-prompt.md` in the persona's directory, the agent definition,
          `AGENTS.md` and `.agents/hooks.json` in the workspace
    Raises:
        - RuntimeError when the engine binary is a snap install (D34); the check reads the engine's binary, not the wrapper
        - ValueError for an engine or a mode the adapter does not launch
    """
    engine_argv = jetski_family.build_launch_line( manifest.engine, manifest.model, manifest.role, row.conversation_id, manifest.mode )
    jetski_family.refuse_snap_binary( engine_argv[ 0 ] )
    command     = capacity.build_scope_command( row.persona_id, context.memory.cap_bytes, engine_argv ) if context.use_scope else list( engine_argv )
    layers      = build_layers( manifest )
    prompt      = build_system_prompt( layers )
    workspace   = Path( row.workspace )
    persona_directory = Path( context.persona_directory )
    files = { str( persona_directory / name ): text for name, text in layers.items() }
    files[ str( persona_directory / SYSTEM_PROMPT_FILE ) ]                        = prompt
    files[ str( workspace / AGENT_DIRECTORY / f"{manifest.role}.md" ) ]           = build_agent_definition( manifest, prompt )
    files[ str( workspace / MANDATES_FILE ) ]                                     = build_mandates( workspace )
    files[ str( workspace / HOOKS_FILE ) ]                                        = build_hooks_document( context.python )
    return Launch( engine_argv, command, build_spawn_environment( manifest, row, context ), files )


def write_launch_files( files ):
    """
    Requires:
        - files maps full paths to text

    Ensures:
        - each file is written whole, its folders made, to a temporary file in the same folder and then renamed over any
          earlier copy, so a respawn with a changed manifest or kernel version takes effect and a reader never sees half a file
    """
    for path, text in files.items():
        os.makedirs( os.path.dirname( path ), exist_ok=True )
        temporary = path + ".tmp"
        with open( temporary, "w", encoding="utf-8" ) as handle:
            handle.write( text )
            handle.flush()
            os.fsync( handle.fileno() )
        os.replace( temporary, path )
