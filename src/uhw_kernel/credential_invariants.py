"""
Run credential checks at every kernel start before starting the first persona.

The owner address comes from `kernel lupin owner file`, already read by `card_post.read_owner_address`. Mode checks cover three fixed paths: the credential folder, the service-login file, and the file named by `kernel lupin key file`. The `home` argument is the kernel account's home folder, or a temporary folder in tests. This module uses the standard library only, with no third-party dependencies.
"""
import configparser
import os

from uhw_kernel.socket_sign_in import find_sign_in_fault, read_sign_in

CREDENTIAL_FOLDER  = ".lupin"
SERVICE_LOGIN_FILE = "config"
OWNER_SECTION      = "owner"

class KernelRefused( Exception ):
    """The kernel does not start; the text is what is reported."""

def list_credential_paths( home, key_file ):
    """
    Return the three credential paths checked at startup.

    Requires:
        - `key_file` is the full path returned by `lupin_connection.load_lupin_connection`.

    Ensures:
        - Returns the credential folder, the service-login file, and `key_file` in that order.

    Raises:
        - nothing
    """
    folder = os.path.join( home, CREDENTIAL_FOLDER )
    return ( folder, os.path.join( folder, SERVICE_LOGIN_FILE ), key_file )

def check_credential_invariants( home, key_file, approver_accounts ):
    """
    Verify that credential files and service logins satisfy all security invariants.

    Requires:
        - approver_accounts is the effective approver map of `GET /api/tasks/approval-settings`, or its accounts.

    Ensures:
        - Returns nothing when all three checks pass.

    Raises:
        - KernelRefused when the service-login file contains an `[owner]` section.
        - KernelRefused when a service login is also an approver account.
        - KernelRefused when another account can reach any of the three credential paths.
    """
    parser = configparser.ConfigParser( interpolation=None )
    parser.read( os.path.join( home, CREDENTIAL_FOLDER, SERVICE_LOGIN_FILE ) )
    if OWNER_SECTION in parser:
        raise KernelRefused( "[owner] section in ~/.lupin/config: remove it" )
    service = { parser[ section ].get( "email", "" ).lower() for section in parser.sections() if parser[ section ].get( "email" ) }
    clash   = service & { str( account ).lower() for account in approver_accounts }
    if clash:
        raise KernelRefused( f"service login on the approver map: {sorted( clash )}" )
    for path in list_credential_paths( home, key_file ):
        if os.path.exists( path ) and os.stat( path ).st_mode & 0o007:
            raise KernelRefused( f"{path} is readable by other accounts: files 640, directories 750" )

def read_service_login( home, section ):
    """
    Read service login credentials for a section from `~/.lupin/config`.

    The file is read on each call. The caller must not retain the password beyond sign-in.

    Requires:
        - `section` is the value of `kernel lupin sign in section`.

    Ensures:
        - Returns the result of `socket_sign_in.read_sign_in` on `~/.lupin/config`.
        - Returns `((address, password), None)` on success, or `(None, sentence)` on failure.
        - The error sentence never contains the password.
        - An unreadable file is treated as an empty file.

    Raises:
        - nothing
    """
    path = os.path.join( home, CREDENTIAL_FOLDER, SERVICE_LOGIN_FILE )
    try:
        with open( path, encoding="utf-8" ) as handle: text = handle.read()
    except OSError:
        text = ""
    return read_sign_in( text, section )

def check_sign_in( home, section, owner_address, approver_accounts ):
    """
    Verify the service sign-in section exists and is distinct from owner and approvers.

    Requires:
        - `section` is the value of `kernel lupin sign in section`.
        - `owner_address` is the address named by the owner file.
        - `approver_accounts` is the effective approver map of `GET /api/tasks/approval-settings`, or its accounts.

    Ensures:
        - Returns nothing when the section exists and holds an address and a password.
        - The sign-in address is neither the owner's nor an approver's.

    Raises:
        - KernelRefused when a check fails, with one sentence naming the check and never the password.
    """
    sign_in, sentence = read_service_login( home, section )
    if sign_in is None: raise KernelRefused( sentence )
    fault = find_sign_in_fault( sign_in[ 0 ], owner_address, approver_accounts )
    if fault is not None: raise KernelRefused( fault )
