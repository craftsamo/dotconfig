"""What the shells held by macOS's sandbox have in common, in the language ``sandbox-exec`` reads.

A profile denies everything first and then names what a command needs. macOS judges the real path of a file, whatever
name, link or spelling a command used for it, and every process a command starts stays inside. Of two rules that match,
the later one holds. Each shell's plugin builds its profile from these parts.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
import re

SANDBOX_EXEC = "/usr/bin/sandbox-exec"

# The system's programs, libraries, fonts and settings.
SYSTEM = ("/System", "/usr", "/bin", "/sbin", "/Library/Apple", "/Library/Fonts", "/private/etc",
          "/private/var/db/dyld", "/private/var/db/timezone", "/private/var/select")
# Homebrew's programs, and of its settings and state only what draws text and pictures.
HOMEBREW = tuple(f"/opt/homebrew/{name}" for name in (
    "bin", "sbin", "lib", "libexec", "opt", "Cellar", "Frameworks", "share", "etc/fonts", "etc/ImageMagick-7",
    "var/cache/fontconfig"))
DEVICES = ("/dev/null", "/dev/zero", "/dev/random", "/dev/urandom", "/dev/tty", "/dev/dtracehelper")
DESCRIPTORS = "/dev/fd"  # a folder, so it is opened with all that is in it

# Bash keeps a here-document in a file of this name. The system's own takes no folder of ours for it: where it may not
# write in this one it tries the folder the command works in, which is closed outside a job folder.
BASH_FOLDER = "/private/var/tmp"
HERE_DOCUMENT = rf"^{BASH_FOLDER}/sh-thd-[0-9]+$"

# launchd lets any program of the user disable a service, so its client does not start.
CLOSED_PROGRAMS = ("/bin/launchctl",)

# What APFS takes for ASCII letters beside their capitals, by the letters each stands for: the long s, the Kelvin sign
# and the ligature of f and i. A name is closed only where these are matched too.
LOOK_ALIKES = {"s": "\u017f", "k": "\u212a", "fi": "\ufb01"}

# The services a program asks for user names, fonts and the place of its cache. The keychain, the clipboard, the screen,
# Apple events and the launching of programs are services as well, and so is the check of a certificate, which fetches
# an address the certificate names.
SERVICES = ("com.apple.system.opendirectoryd.libinfo", "com.apple.fonts", "com.apple.bsd.dirhelper")
# Chromium's processes find each other under names of its own.
CHROMIUM_SERVICES = "org.chromium."
# The graphics processor, for a page that stands in space: the device, the memory its pictures lie in, and the service
# that translates a shader for it.
GRAPHICS_DEVICES = ("AGXDeviceUserClient", "IOSurfaceRootUserClient")
GRAPHICS_SERVICE = "com.apple.MTLCompilerService"
# What a program reads of the machine and the kernel. The list of processes and their arguments is not here.
SYSCTLS = ("hw.", "machdep.", "vm.", "kern.os", "kern.version", "kern.hostname", "kern.argmax", "kern.max",
           "kern.ngroups", "kern.usrstack", "kern.secure_kernel", "kern.boottime", "kern.bootargs",
           "kern.tcsm_", "kern.willshutdown", "kern.iossupportversion", "security.mac.", "sysctl.")


def text(value) -> str:
    """``value`` as a string of the profile's language."""
    value = str(value)
    if '"' in value or "\\" in value or "\n" in value:
        raise ValueError(f"a sandbox profile cannot name {value!r}")
    return f'"{value}"'


def pattern(expression: str) -> str:
    if '"' in expression or "\n" in expression:
        raise ValueError(f"a sandbox profile cannot match {expression!r}")
    return f'(regex #"{expression}")'


def spelled(name: str) -> str:
    """An expression for ``name`` in every spelling that APFS takes for the same file."""
    return "".join(map(_any_case, re.findall("[fF][iI]|.", name, re.DOTALL)))


def _any_case(part: str) -> str:
    """One letter, or the two that a ligature stands for, as an expression; anything else as itself."""
    if not (part.isascii() and part.isalpha()):
        return re.escape(part)
    written = "".join(f"[{letter.lower()}{letter.upper()}]" for letter in part)
    other = LOOK_ALIKES.get(part.lower())
    return f"({written}|{other})" if other else written


def rule(action: str, filters: Iterable[str], verb: str = "allow") -> str:
    return f"({verb} {action}\n  " + "\n  ".join(filters) + ")"


def subpaths(paths: Iterable) -> list[str]:
    return [f"(subpath {text(path)})" for path in paths]


def literals(paths: Iterable) -> list[str]:
    return [f"(literal {text(path)})" for path in paths]


def job_folders(root: Path, job_dir: str, areas: Iterable[Path]) -> tuple[str, str]:
    """What a shell writes of the workspace: all that lies below a job folder. And what is made as a folder and then
    stays as it is: a job folder, with the ``.agent`` a Group lacks."""
    groups = "|".join(re.escape(area.name) for area in areas)
    group = f"(({groups})/[^/]+/)?" if groups else ""
    jobs = f"^{re.escape(str(root))}/{group}{re.escape(job_dir)}"
    return f"{jobs}/[^/]+/", f"{jobs}(/[^/]+)?$"


def opening(sysctls: Iterable[str] = ()) -> tuple[str, ...]:
    """The first rules of every profile: nothing is open, programs run and signal each other, and the machine may be
    asked what it is, ``sysctls`` beyond what every shell may ask."""
    return (
        "(version 1)",
        "(deny default)",
        "(allow process-exec process-fork)",
        rule("process-exec", literals(CLOSED_PROGRAMS), verb="deny"),
        "(allow signal (target same-sandbox))",
        # Whether a process is there, by a signal that is none: so the runtime follows a command in the background.
        "(allow signal (signal-number 0))",
        "(allow process-info* (target same-sandbox))",
        rule("sysctl-read", [f"(sysctl-name-prefix {text(name)})" for name in (*SYSCTLS, *sysctls)]),
        "(allow file-read-metadata)",
    )


def kept(folders: Iterable[Path]) -> str:
    """The folders a shell writes in, which stay where they are. One that a command put a link in the place of would
    open what lies behind the link: the next profile names a folder by its real path. It goes at the end of a
    profile."""
    return rule("file-write-create file-write-unlink", literals(folders), verb="deny")


def here_documents() -> str:
    return f"(allow file-read* file-write* (require-all (vnode-type REGULAR-FILE) {pattern(HERE_DOCUMENT)}))"


def services(more: Iterable[str] = (), devices: Iterable[str] = ()) -> tuple[str, ...]:
    """The system's services and devices a command may reach, ``more`` and ``devices`` beyond what every shell has."""
    return (
        rule("mach-lookup", [*(f"(global-name {text(name)})" for name in (*SERVICES, *more)),
                             f"(global-name-prefix {text(CHROMIUM_SERVICES)})",
                             f"(xpc-service-name {text(GRAPHICS_SERVICE)})"]),
        rule("iokit-open", [f"(iokit-user-client-class {text(name)})" for name in (*GRAPHICS_DEVICES, *devices)]),
        rule("mach-register", [f"(global-name-prefix {text(CHROMIUM_SERVICES)})"]),
        "(allow ipc-posix-sem ipc-posix-shm*)",
    )
