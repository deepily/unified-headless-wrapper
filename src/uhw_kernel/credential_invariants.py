"""The credential checks the kernel makes at every start, before the first persona is started (D50, credential exposure).

Rulings of 2026-11-06 (D50, part 1, Section 4.4 as amended 2026-11-09) and of 2026-11-30 (row 177 of "Outstanding actions"):
  1  the owner's user id is not kernel configuration; the owner is named by the file `kernel lupin owner file` names,
     which `card_post.read_owner_address` has already read when this runs, so nothing here asks for it again
  2  the paths whose modes are checked are three, fixed here and in no setting: Lupin's credential folder, the
     service-login file, and the file `kernel lupin key file` names
The standard library only. `home` is the home folder of the kernel's account; a test passes a temporary one.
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
    Requires: key_file is the key file's full path, as `lupin_connection.load_lupin_connection` returned it
    Ensures : the three paths the start checks, in order: the folder, the service-login file, the key file
    """
    folder = os.path.join( home, CREDENTIAL_FOLDER )
    return ( folder, os.path.join( folder, SERVICE_LOGIN_FILE ), key_file )

def check_credential_invariants( home, key_file, approver_accounts ):
    """
    Requires: approver_accounts is the effective approver map of `GET /api/tasks/approval-settings`, or its accounts
    Ensures : returns nothing when the three checks pass
    Raises  : KernelRefused for an `[owner]` section in the service-login file; for a service login that is also an
              approver account; for one of the three paths that another account can reach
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
    Requires: section is the value of `kernel lupin sign in section`
    Ensures : `socket_sign_in.read_sign_in` on `~/.lupin/config` as it is now: ( ( address, password ), None ), or ( None, sentence )
              where the sentence never holds the password; a file that cannot be opened reads as an empty one. The file is read
              at each call, and the caller keeps the password no longer than the sign-in
    """
    path = os.path.join( home, CREDENTIAL_FOLDER, SERVICE_LOGIN_FILE )
    try:
        with open( path, encoding="utf-8" ) as handle: text = handle.read()
    except OSError:
        text = ""
    return read_sign_in( text, section )

def check_sign_in( home, section, owner_address, approver_accounts ):
    """
    The two clauses Credential-2 gains with the socket (row 210, part 3, checks a, b and c; check d is the modes above).

    Requires: section is the value of `kernel lupin sign in section`; owner_address is the address the owner file names;
              approver_accounts is the effective approver map of `GET /api/tasks/approval-settings`, or its accounts
    Ensures : returns nothing when the section exists and holds an address and a password, and its address is neither the
              owner's nor an approver's
    Raises  : KernelRefused with one sentence that names the check and never the password
    """
    sign_in, sentence = read_service_login( home, section )
    if sign_in is None: raise KernelRefused( sentence )
    fault = find_sign_in_fault( sign_in[ 0 ], owner_address, approver_accounts )
    if fault is not None: raise KernelRefused( fault )
