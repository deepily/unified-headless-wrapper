"""
Say whether this host can make scopes, in one place.

A host makes scopes when `systemd-run` is installed. The kernel's start and `PersonaHost.use_scope` both ask here, so they cannot disagree. `use_scope` is what `GET /status` and `kernel.started` report as `can_scope`.
"""
import shutil


def find_host_can_scope():
    """
    Find out whether this host can make scopes.

    Ensures:
        - returns True exactly when `systemd-run` is found on the path
        - returns a bool

    Raises:
        - nothing
    """
    return shutil.which( "systemd-run" ) is not None
