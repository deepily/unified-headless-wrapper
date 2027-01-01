"""
Render the skills a persona is given from the pinned planning-is-prompting commit.

`workflow/SKILLS.yaml` maps each group to its skills and their workflow files. A skill's folder holds `SKILL.md`,
rendered from its template, and `WORKFLOW.md`, the workflow byte for byte. The render reads nothing itself: it is
handed the function that reads a file of the pinned commit. `expand_skill` alone reads a persona's own tree, and
follows no link there.
"""
import os
import re

import yaml

from uhw_kernel.file_reading import NotPlainFile, read_plain_text
from uhw_kernel.rendered_places import FOLDER_FLAGS

SKILLS_LIST_PATH     = "workflow/SKILLS.yaml"
GLOBAL_MANDATES_PATH = "global/CLAUDE.md"
TOKEN_PATTERN        = re.compile( r"\{\{([A-Z_]+)\}\}" )
NAME_PATTERN         = re.compile( r"^[A-Za-z0-9][A-Za-z0-9._-]*$" )      # one part of a path: no separator and no `..`
SKILLS_PARTS         = ( ".agents", "skills" )                               # the Jetski family's skills folder, the kernel's whole
COMMAND_PATTERN      = re.compile( r"^/(\S+)" )                              # the command a body opens with


class PinError( ValueError ):
    """The checkout, the lock or a pinned file cannot be used; the message says which."""


def render_template( text, values ):
    """
    Replace the named `{{NAME}}` tokens of a template.

    Requires:
        - values maps a token's name to its text.

    Ensures:
        - Each `{{NAME}}` whose name is in `values` is replaced once; any other is left as written.
        - A value holding a token is not replaced again.

    Raises:
        - nothing
    """
    return TOKEN_PATTERN.sub( lambda found: values.get( found[ 1 ], found[ 0 ] ), text )


def parse_skills_list( text ):
    """
    Parse `workflow/SKILLS.yaml`.

    Ensures:
        - Returns { group: { skill name: workflow file name } }.

    Raises:
        - PinError when the text is no such mapping, or a name is not one part of a path.
    """
    refusal = f"planning-is-prompting's {SKILLS_LIST_PATH} is not a mapping of groups to skills and their workflow files"
    try: document = yaml.safe_load( text )
    except ( yaml.YAMLError, ValueError, RecursionError, LookupError, AttributeError, TypeError ) as error:      # the last three: a tag its value does not fit
        raise PinError( f"{refusal} ({type( error ).__name__}: {error})" ) from error
    fault = PinError( refusal )
    if not isinstance( document, dict ): raise fault
    for skills in document.values():
        if not isinstance( skills, dict ): raise fault
        for name, workflow in skills.items():
            if not all( isinstance( part, str ) and NAME_PATTERN.fullmatch( part ) for part in ( name, workflow ) ): raise fault
    return document


def build_skill_files( read, groups, values ):
    """
    Render the skills of the project's groups.

    Requires:
        - read( path ) returns the text of a file of the pinned commit and raises `PinError` when it holds none.
        - groups is the project's `skill_groups`; values maps a token's name to its text.

    Ensures:
        - Returns { path below the skills folder: text }: `<name>/SKILL.md` rendered and `<name>/WORKFLOW.md` as read.
        - A group the list does not name gives no skill.

    Raises:
        - PinError when the list, a listed template or a listed workflow is missing or cannot be used.
    """
    listed, files = parse_skills_list( read( SKILLS_LIST_PATH ) ), {}
    for group in groups:
        for name, workflow in ( listed.get( group ) or {} ).items():
            files[ f"{name}/SKILL.md" ]    = render_template( read( f"workflow/slash-command-templates/{name}-template.md" ), values )
            files[ f"{name}/WORKFLOW.md" ] = read( f"workflow/{workflow}" )
    return files


def read_skill_text( workspace, name ):
    """
    Return the text of a skill rendered into a persona's tree, or None.

    Requires:
        - workspace is the persona's worktree; name is one part of a path.

    Ensures:
        - Each folder below the worktree and the file itself are opened without following a link.
        - Returns None when there is no such plain file, or it is not UTF-8 text.

    Raises:
        - nothing
    """
    opened = []
    try:
        opened.append( os.open( workspace, os.O_RDONLY | os.O_DIRECTORY ) )
        for part in ( *SKILLS_PARTS, name ): opened.append( os.open( part, FOLDER_FLAGS, dir_fd=opened[ -1 ] ) )
        found = read_plain_text( opened[ -1 ], "SKILL.md" )
        return None if found is None else found.decode( "utf-8" )
    except ( OSError, ValueError, NotPlainFile ): return None
    finally:
        for descriptor in opened: os.close( descriptor )


def expand_skill( body, workspace ):
    """
    Replace the `/name` a body opens with by that persona's rendered skill.

    Requires:
        - body is a message's text; workspace is the persona's worktree.

    Ensures:
        - Returns the `SKILL.md` of the named skill followed by the rest of the body as written.
        - Returns the body unchanged when it opens with no command, the name is not one part of a path, or no such skill is rendered.

    Raises:
        - nothing
    """
    found = COMMAND_PATTERN.match( body )
    if found is None or not NAME_PATTERN.fullmatch( found[ 1 ] ): return body
    text = read_skill_text( workspace, found[ 1 ] )
    return body if text is None else text + body[ found.end(): ]
