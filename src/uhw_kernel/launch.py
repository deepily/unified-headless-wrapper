"""
Build a persona's launch command, environment, and startup files.

`build_launch` turns a filled manifest and registry row into a `Launch`. A `Launch` holds `engine_argv`, the scoped `command`, environment variables, and files written idempotently before startup, and before the box's line is built. The snap check reads `engine_argv[ 0 ]` because `command[ 0 ]` is `systemd-run` when a memory cap applies. The launch line sets `--mode` from `launch_mode` and omits heap variables for AGY and Claude Code. The hook config registers the shim file by its full path, and `AGENTS.md` copies `CLAUDE.md` and `CLAUDE.local.md` from the worktree.
"""
import hashlib
import importlib.util
import json
import os
import shlex
from dataclasses import dataclass, field
from pathlib import Path

from uhw_kernel import capacity, launch_environment, manifest as manifest_module, rendered_places
from uhw_kernel.config.engine_account_settings import FILE_STORAGE_ENVIRONMENT
from uhw_kernel.engines import jetski_family
from uhw_kernel.settings_digest import compute_canonical_digest, compute_text_digest
from uhw_kernel.skill_files import GLOBAL_MANDATES_PATH, SKILLS_PARTS, PinError, build_skill_files
from uhw_kernel.shim.jetski_family_hook import render_hook_limit

LAYER_FILES            = ( "kernel-contract.md", "role-charter.md", "instructions.md", "format-rules.md" )   # layers 1 to 4, in this order
SYSTEM_PROMPT_FILE     = "system-prompt.md"
AGENT_DIRECTORY        = ".agents/agents"
HOOKS_FILE             = ".agents/hooks.json"
RECORD_FILE            = os.path.join( rendered_places.LUPIN_FOLDER, "mandates.md" )    # the mandates' file of record
MANDATES_FILE          = rendered_places.MANDATES_FILE
SHIM_FILE              = Path( importlib.util.find_spec( "uhw_kernel.shim.jetski_family_hook" ).origin )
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
    persona_directory         : str    # `personas/<persona_id>`: where the layer files and the prompt record are written
    kernel_socket             : str    # `LUPIN_KERNEL_SOCKET`
    api_url                   : str    # `LUPIN_API_URL`
    python                    : str    # the interpreter the hook shim runs under
    memory                    : object # the engine's EngineMemory row (`reserve_bytes`, `cap_bytes`, `heap_mebibytes`)
    use_scope                 : bool   # False when the host cannot make a scope and the class allows an uncapped start
    gate_retry_seconds        : int    # `LUPIN_GATE_RETRY_SECONDS`: the value of `kernel gate retry seconds`
    gate_unreachable_decision : str    # `LUPIN_GATE_UNREACHABLE`: `allow` only when `kernel gate unreachable decision` says `allow`, else `deny`
    client_build              : str    # `LUPIN_CLIENT_BUILD`: the kernel's version word
    client_api                : int    # `LUPIN_CLIENT_API`: the control API's contract number, `API_VERSION`
    application_timezone      : str    # `LUPIN_APP_TIMEZONE`: the value of `app timezone`, an IANA name
    box                       : object = None   # ( words ) -> the boxed words, with `kernel gate box enabled = true`; None launches bare
    render                    : object = None   # ( files ) -> None, writes the launch's files; run before `box`, which refuses a place that does not exist
    source                    : object = None   # the `PinnedSource` of a persona's launch; None for a launch that renders nothing of PiP


@dataclass
class PinnedSource:
    """What one launch renders from the project file and the pinned planning-is-prompting commit."""
    project : object     # the `ProjectFile` read for this launch
    commit  : str        # the lock's commit
    read    : object     # ( path ) -> the text of that file of the commit; `PinError` when the commit holds none
    mirror  : str        # `LUPIN_MEMENTO_MIRROR`: the repository's folder of the memento mirror


BOX_MODULE                      = "uhw_trust_gate.box_line"     # loaded by name, at a boxed launch alone
BOX_REFUSED, HOOK_CHECK_FAILED  = "box_refused", "hook_check_failed"
SETTINGS_UNREADABLE             = "configuration"
PROTECTED_FOLDER_REFUSED        = "protected_folder_refused"


class LaunchRefused( Exception ):
    """
    A launch refused before any process starts.

    `reason_word` is one of the words above; `sentence` is the refusal in words; `key` names the settings key, when one is at fault.
    """

    def __init__( self, reason_word, sentence, key=None ):
        """
        Ensures:
            - `sentence` is one line with no double quote, and never blank.
        """
        self.reason_word = reason_word
        self.sentence    = " ".join( str( sentence ).split() ).replace( '"', "'" ) or "no reason was given"
        self.key         = key
        super().__init__( self.sentence )


@dataclass
class Launch:
    """
    One persona's launch.

    `files` maps a full path to its text, written idempotently before the process starts.
    """
    engine_argv : list
    command     : list
    environment : dict
    files       : dict                        = field( default_factory=dict )
    box         : object                      = None     # the function that boxes a line, when this launch is boxed
    planning_is_prompting_commit : str | None = None     # the commit rendered, or None
    mandates_sha256              : str | None = None     # the digest of `.lupin/mandates.md`, or None

    @property
    def boxed( self ):
        """Ensures: True when `command` holds the box's line."""
        return self.box is not None


def compute_launch_digest( launch ):
    """
    Give the digest of a launch as built, which tells a held launch from a changed one.

    Requires:
        - launch has `command`, `environment` and `files`

    Ensures:
        - returns one digest of the command line (which holds the box's line), the environment and the launch files
        - the kernel's own environment, the workspace and the box's function are not covered

    Raises:
        - TypeError when one of the three holds something JSON cannot write
    """
    return compute_canonical_digest( { "command": launch.command, "environment": launch.environment, "files": launch.files } )


def build_format_rules_version():
    """
    Return the short SHA-256 version hash of FORMAT_RULES.

    Logged per turn to identify the active format rules.

    Ensures:
        - returns the first eight hex digits of the UTF-8 SHA-256 digest of FORMAT_RULES

    Raises:
        - nothing
    """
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
    Build the markdown text for `.agents/agents/<role>.md`.

    Ensures:
        - Returns YAML frontmatter followed by `system_prompt` as the body.
        - Frontmatter includes `name` as the role, `description`, and `tools` from the manifest's built-in tools.
        - Listed tool names use current names and never include `manage_task`.

    Raises:
        - nothing
    """
    tools = ", ".join( manifest_module.get_native_tools( manifest ) )
    return f"---\nname: {manifest.role}\ndescription: Lupin persona, role {manifest.role}.\ntools: [{tools}]\n---\n\n" + system_prompt


def build_hooks_document( python, retry_seconds ):
    """
    Build the `.agents/hooks.json` document with the shim as the PreToolUse hook.

    Requires:
        - retry_seconds is a whole number of seconds, the value of `kernel gate retry seconds`.

    Ensures:
        - Returns indented JSON with a trailing newline in the named-set form.
        - Registers the shim command for every tool.
        - The hook's `timeout` is the shim's `render_hook_limit` for `retry_seconds`: the retry seconds plus 10.
        - The command is `python` and the shim file's full path, each quoted with `shlex.quote`, so a path with a space is one word.

    Raises:
        - nothing
    """
    command = f"{shlex.quote( str( python ) )} {shlex.quote( str( SHIM_FILE ) )}"
    document = { HOOK_SET_NAME: { "PreToolUse": [ { "matcher": "*", "hooks": [ { "type": "command", "command": command, "timeout": render_hook_limit( retry_seconds ) } ] } ] } }
    return json.dumps( document, indent=2 ) + "\n"


def build_mandates( workspace, global_text="" ):
    """
    Join the mandates a persona is given, in their order.

    Requires:
        - workspace is a Path; global_text is PiP's `global/CLAUDE.md` of the pinned commit, or empty.

    Ensures:
        - layer 5 for the Jetski family: `global_text`, then `CLAUDE.md`, then `CLAUDE.local.md` of the worktree, each present
          text whole, one blank line between, a trailing newline; empty when there is none
        - each file is read only when it is a plain file, by `rendered_places.read_mandates`; no link is followed

    Raises:
        - LaunchRefused (`protected_folder_refused`) when the worktree or a file at either name cannot be taken
    """
    try: parts = rendered_places.read_mandates( str( workspace ) )
    except rendered_places.RenderRefused as refusal: raise LaunchRefused( PROTECTED_FOLDER_REFUSED, refusal ) from None
    parts = [ global_text, *parts ] if global_text else parts
    return "\n\n".join( parts ) + ( "\n" if parts else "" )


def build_spawn_environment( manifest, row, context ):
    """
    Build the environment dictionary for spawning an engine process.

    Requires:
        - manifest is filled.
        - row has `persona_id` and `sender_id`.
        - context is a LaunchContext.

    Ensures:
        - Returns `LUPIN_PERSONA_ID`, `LUPIN_SENDER_ID`, `LUPIN_ENGINE`, `LUPIN_KERNEL_SOCKET`, and `LUPIN_API_URL`, with no API key.
        - Returns the shim's five: `LUPIN_GATE_RETRY_SECONDS`, `LUPIN_GATE_UNREACHABLE`, `LUPIN_CLIENT_BUILD`, `LUPIN_CLIENT_API` and `LUPIN_APP_TIMEZONE`, each as text.
        - Merges engine runtime settings from `launch_environment.build_launch_environment`.
        - Merges `FILE_STORAGE_ENVIRONMENT` for every engine, so an engine reads the same sign-in the usage read does.
        - For Jetski, includes the relaunch switch and heap limit when a heap is set.
        - For AGY, adds no further runtime variables because its bound is the scope cap.

    Raises:
        - nothing
    """
    environment = { "LUPIN_PERSONA_ID": row.persona_id, "LUPIN_SENDER_ID": row.sender_id, "LUPIN_ENGINE": manifest.engine,
                    "LUPIN_KERNEL_SOCKET": context.kernel_socket, "LUPIN_API_URL": context.api_url,
                    "LUPIN_GATE_RETRY_SECONDS": str( context.gate_retry_seconds ), "LUPIN_GATE_UNREACHABLE": context.gate_unreachable_decision,
                    "LUPIN_CLIENT_BUILD": context.client_build, "LUPIN_CLIENT_API": str( context.client_api ),
                    "LUPIN_APP_TIMEZONE": context.application_timezone }
    environment.update( launch_environment.build_launch_environment( manifest.engine, context.memory ) )
    environment.update( FILE_STORAGE_ENVIRONMENT )
    if context.source is not None:
        environment.update( { "LUPIN_WORKSPACE"                   : row.workspace, "LUPIN_SKILLS_DIR": os.path.join( row.workspace, *SKILLS_PARTS ),
                              "LUPIN_MANDATES_FILE"               : os.path.join( row.workspace, RECORD_FILE ), "LUPIN_MEMENTO_MIRROR": context.source.mirror,
                              "LUPIN_PLANNING_IS_PROMPTING_COMMIT": context.source.commit } )
    return environment


def build_pinned_files( workspace, source ):
    """
    Render what a launch takes from the pinned commit, before any file is written.

    Requires:
        - workspace is a Path; source is the launch's `PinnedSource`.

    Ensures:
        - returns ( PiP's global mandates, { full path: text } of the skills of the project's groups ).

    Raises:
        - LaunchRefused (`configuration`) naming the file the commit lacks or that cannot be used
    """
    values = { "SHORT_PROJECT_PREFIX": source.project.prefix, "WORKING_DIRECTORY": str( workspace ), "HISTORY_FILE": source.project.history_file,
               "TODO_FILE"           : source.project.todo_file, "PLANNING_IS_PROMPTING_COMMIT": source.commit }
    try:
        global_text = source.read( GLOBAL_MANDATES_PATH )
        skills      = build_skill_files( source.read, source.project.skill_groups, values )
    except PinError as error: raise LaunchRefused( SETTINGS_UNREADABLE, f"the launch is refused: {error}" ) from None
    return global_text, { str( workspace.joinpath( *SKILLS_PARTS, name ) ): text for name, text in skills.items() }


def build_launch( manifest, row, context ):
    """
    Build the launch command, environment, and files for a Jetski-family persona.

    Requires:
        - `manifest` is filled and validates.
        - `row` is the persona's registry row (`persona_id`, `sender_id`, `conversation_id`, `workspace`).
        - `context` is a `LaunchContext`.

    Ensures:
        - `engine_argv` is the Jetski-family launch line for `manifest` with model, role as `--agent`, and engine mode words.
        - `engine_argv` includes `--conversation` only when `row` has a conversation ID.
        - With `context.render`, the files are handed to it before the box's line is built, so a launch the box refuses leaves them in place.
        - With `context.box`, the line launched is `context.box( engine_argv )`; `engine_argv` stays the engine's own words.
        - `command` wraps the line launched in the persona's scope when `context.use_scope` is true, else copies it.
        - `files` maps layer files and `system-prompt.md` into the persona's directory.
        - `files` maps the agent definition, `AGENTS.md`, and `.agents/hooks.json` into the workspace.
        - With `context.source`, `files` also maps each skill's two files and `.lupin/mandates.md`, the same text as `AGENTS.md`,
          and the launch carries the commit and the mandates' digest.

    Raises:
        - RuntimeError when the engine binary is a snap install; the check inspects the engine binary itself.
        - LaunchRefused (`box_refused`) when `context.box` raises anything.
        - LaunchRefused (`configuration`) as `build_pinned_files` does, before anything is written.
        - LaunchRefused (`protected_folder_refused`) as `build_mandates` does, before anything is written.
        - whatever `context.render` raises.
        - ValueError when the adapter does not launch the requested engine or mode.
    """
    engine_argv = jetski_family.build_launch_line( manifest.engine, manifest.model, manifest.role, row.conversation_id, manifest.mode )
    jetski_family.refuse_snap_binary( engine_argv[ 0 ] )
    layers                                                                        = build_layers( manifest )
    prompt                                                                        = build_system_prompt( layers )
    workspace                                                                     = Path( row.workspace )
    persona_directory                                                             = Path( context.persona_directory )
    files                                                                         = { str( persona_directory / name ): text for name, text in layers.items() }
    files[ str( persona_directory / SYSTEM_PROMPT_FILE ) ]                        = prompt
    files[ str( workspace / AGENT_DIRECTORY / f"{manifest.role}.md" ) ]           = build_agent_definition( manifest, prompt )
    global_text, skills                                                           = build_pinned_files( workspace, context.source ) if context.source is not None else ( "", {} )
    mandates                                                                      = build_mandates( workspace, global_text )
    files.update( skills )
    files[ str( workspace / MANDATES_FILE ) ]                                     = mandates
    if context.source is not None: files[ str( workspace / RECORD_FILE ) ]        = mandates
    files[ str( workspace / HOOKS_FILE ) ]                                        = build_hooks_document( context.python, context.gate_retry_seconds )
    if context.render is not None: context.render( files )
    line = list( engine_argv )
    if context.box is not None:
        try: line = list( context.box( list( engine_argv ) ) )
        except Exception as problem: raise LaunchRefused( BOX_REFUSED, f"the box cannot be built: {problem}" ) from None   # whatever it raises
    command  = capacity.build_scope_command( row.persona_id, context.memory.cap_bytes, line ) if context.use_scope else line
    launched = Launch( engine_argv, command, build_spawn_environment( manifest, row, context ), files, context.box )
    if context.source is not None:
        launched.planning_is_prompting_commit, launched.mandates_sha256 = context.source.commit, compute_text_digest( mandates )
    return launched


def write_launch_files( files ):
    """
    Write the kernel's own files, outside any worktree.

    Requires:
        - files maps full paths to text

    Ensures:
        - each file is written whole, its folders made, by `rendered_places.write_whole_file`, so a respawn with a changed
          manifest or kernel version takes effect and a reader never sees half a file
    """
    for path, text in files.items():
        os.makedirs( os.path.dirname( path ), exist_ok=True )
        rendered_places.write_whole_file( path, text )


def render_launch_files( workspace, files, owned=() ):
    """
    Write one launch's files: those inside the worktree by the checked render, then the rest.

    Requires:
        - workspace is the persona's worktree; files maps full paths to text; owned is `render_worktree`'s.

    Ensures:
        - The files inside the worktree are written first, by `rendered_places.render_worktree`; a refusal writes none of the others.

    Raises:
        - LaunchRefused (`protected_folder_refused`) with the render's sentence
        - OSError when a file outside the worktree cannot be written
    """
    inside = { path: text for path, text in files.items() if Path( path ).is_relative_to( workspace ) }
    try: rendered_places.render_worktree( str( workspace ), inside, owned=owned )
    except rendered_places.RenderRefused as refusal: raise LaunchRefused( PROTECTED_FOLDER_REFUSED, refusal ) from None
    write_launch_files( { path: text for path, text in files.items() if path not in inside } )
