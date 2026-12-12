"""Check the local faros: handler once without opening the app or passing session data."""

import subprocess
import sys
from pathlib import Path

MAC_HANDLER = """
ObjC.import("AppKit");
const url = $.NSURL.URLWithString("faros://dashboard");
const app = $.NSWorkspace.sharedWorkspace.URLForApplicationToOpenURL(url);
app.isNil() ? "" : ObjC.unwrap($.NSBundle.bundleWithURL(app).bundleIdentifier);
"""


def mac_desktop() -> bool:
    result = subprocess.run(
        ['/usr/bin/osascript', '-l', 'JavaScript', '-e', MAC_HANDLER],
        capture_output=True,
        text=True,
        timeout=3,
        check=True,
    )
    return result.stdout.strip() == 'ai.faros.Faros-Desktop'


def windows_desktop() -> bool:
    if sys.platform != 'win32':
        return False
    import ctypes

    # Ask the shell for the effective protocol association, including per-user overrides.
    query = ctypes.WinDLL('shlwapi').AssocQueryStringW
    executable = ctypes.create_unicode_buffer(32768)
    size = ctypes.c_ulong(len(executable))
    is_protocol, executable_name = 0x1000, 2
    if query(is_protocol, executable_name, 'faros', None, executable, ctypes.byref(size)) != 0:
        return False
    path = Path(executable.value)
    return path.name.casefold() == 'farosdesktop.exe' and path.is_file()


def desktop_platform() -> str | None:
    """A standalone yearbook cannot ask the browser which app owns a URL scheme."""
    try:
        if sys.platform == 'darwin' and mac_desktop():
            return 'mac'
        if sys.platform == 'win32' and windows_desktop():
            return 'windows'
    except (OSError, subprocess.SubprocessError, UnicodeError):
        pass
    return None
