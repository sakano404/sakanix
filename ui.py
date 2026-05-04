"""
ui.py — Terminal I/O: colors, logging, prompts, layout.
No install logic, no shell commands.
"""

import sys
import tty
import termios


# ─────────────────────────────────────────────
#  ANSI
# ─────────────────────────────────────────────
class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    RED     = "\033[31m"
    GREEN   = "\033[32m"
    YELLOW  = "\033[33m"
    CYAN    = "\033[36m"
    WHITE   = "\033[37m"
    BG_BLUE = "\033[44m"


# ─────────────────────────────────────────────
#  STEP COUNTER
# ─────────────────────────────────────────────
_current = 0
_total   = 0

def set_total(n: int):
    global _total
    _total = n


# ─────────────────────────────────────────────
#  LAYOUT
# ─────────────────────────────────────────────
def banner():
    print()
    print(f"{C.BOLD}{C.CYAN}╔══════════════════════════════════════════════╗{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}║          SAKANIX ARCH LINUX INSTALLER        ║{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}╚══════════════════════════════════════════════╝{C.RESET}")
    print(f"{C.DIM}  Automated Arch Linux base system installer{C.RESET}")
    print()

def step(title: str, description: str):
    global _current
    _current += 1
    counter = f"{_current}/{_total}"
    print()
    print(f"{C.BOLD}{C.BG_BLUE}{C.WHITE}  STEP {counter}  {C.RESET}{C.BOLD}{C.CYAN} {title}{C.RESET}")
    print(f"{C.DIM}  ↳ {description}{C.RESET}")
    print(f"{C.DIM}  {'─' * 50}{C.RESET}")

def summary(fields: dict):
    print()
    print(f"{C.BOLD}{C.GREEN}╔══════════════════════════════════════════════╗{C.RESET}")
    print(f"{C.BOLD}{C.GREEN}║        ✔  INSTALLATION COMPLETE!             ║{C.RESET}")
    print(f"{C.BOLD}{C.GREEN}╚══════════════════════════════════════════════╝{C.RESET}")
    print()
    for label, value in fields.items():
        print(f"  {C.BOLD}{label}:{C.RESET} {C.CYAN}{value}{C.RESET}")
    print()
    info("Reboot into your new system:")
    print(f"  {C.BOLD}{C.CYAN}$ umount -R /mnt && reboot{C.RESET}")
    print()


# ─────────────────────────────────────────────
#  LOGGING
# ─────────────────────────────────────────────
def info(msg: str):
    print(f"  {C.CYAN}ℹ{C.RESET}  {msg}")

def ok(msg: str):
    print(f"  {C.GREEN}✔{C.RESET}  {C.GREEN}{msg}{C.RESET}")

def warn(msg: str):
    print(f"  {C.YELLOW}⚠{C.RESET}  {C.YELLOW}{msg}{C.RESET}")

def cmd(command: str):
    print(f"  {C.DIM}$ {command}{C.RESET}")

def fatal(msg: str):
    print()
    print(f"  {C.RED}✖{C.RESET}  {C.RED}{C.BOLD}{msg}{C.RESET}")
    print()
    sys.exit(1)


# ─────────────────────────────────────────────
#  INPUT
# ─────────────────────────────────────────────
def prompt(label: str) -> str:
    """Read a line in raw mode (supports backspace). Rejects empty input."""
    while True:
        sys.stdout.write(f"  {C.BOLD}{C.WHITE}{label}{C.RESET}")
        sys.stdout.flush()

        fd  = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        buf = []

        try:
            tty.setraw(fd)
            while True:
                ch = sys.stdin.read(1)
                if ch in ("\r", "\n"):
                    sys.stdout.write("\n")
                    break
                if ch in ("\x7f", "\b"):
                    if buf:
                        buf.pop()
                        sys.stdout.write("\b \b")
                        sys.stdout.flush()
                    continue
                buf.append(ch)
                sys.stdout.write(ch)
                sys.stdout.flush()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

        value = "".join(buf).strip()
        if value:
            return value
        warn("Input cannot be empty, please try again")

def confirm(label: str) -> bool:
    """Prompt for Y/n. Returns True on Y/y/enter."""
    answer = prompt(label)
    return answer.lower() in ("y", "yes", "")
