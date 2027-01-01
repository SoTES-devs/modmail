"""Console format shared with the other services of the community (bot, API, CMS...)."""

import logging
import os
import re
import traceback

ANSI_ESCAPE = re.compile(r"\x1B\[[0-?]*[ -/]*[@-~]")
SEPARATOR = re.compile(r"^-+$")

# What can never be saved: database passwords and Discord tokens
SECRETS = (
    (re.compile(r"(\b[a-z][a-z0-9+.-]*://)[^\s/@]+@", re.I), r"\1***@"),
    (re.compile(r"\b(webhooks|interactions)/(\d+)/[\w.-]+"), r"\1/\2/***"),
    (re.compile(r"\b[\w-]{23,28}\.[\w-]{6,7}\.[\w-]{27,}\b"), "***"),
)

RESET = "\033[0m"
DIM = "\033[2m"
CYAN = "\033[36m"

# Icon, text color and badge color of each level
LEVELS = {
    logging.DEBUG: ("·", "\033[90m", "\033[100;30m"),
    logging.INFO: ("ℹ", "\033[35m", "\033[45;30m"),
    logging.WARNING: ("⚠", "\033[33m", "\033[43;30m"),
    logging.ERROR: ("✖", "\033[31m", "\033[41;37m"),
    logging.CRITICAL: ("✖", "\033[31m", "\033[41;37m"),
}

MAX_FRAMES = 4


def clean(text):
    text = ANSI_ESCAPE.sub("", text)
    for pattern, replacement in SECRETS:
        text = pattern.sub(replacement, text)
    return text


def describe_exception(error):
    """The error and the lines of our own code, without the ones of the libraries."""
    lines = []

    while error is not None:
        prefix = f"{DIM}causa:{RESET} " if lines else ""
        lines += f"{prefix}{type(error).__name__}: {clean(str(error))}".splitlines()

        frames = traceback.extract_tb(error.__traceback__)
        own_frames = [
            frame
            for frame in frames
            if frame.filename.startswith(os.getcwd()) and "site-packages" not in frame.filename
        ]
        for frame in reversed((own_frames or frames)[-MAX_FRAMES:]):
            file = os.path.relpath(frame.filename) if own_frames else frame.filename
            lines.append(f"{DIM}en{RESET} {CYAN}{file}:{frame.lineno} ({frame.name}){RESET}")

        error = error.__cause__ or (None if error.__suppress_context__ else error.__context__)

    return lines


class ConsoleFormatter(logging.Formatter):
    def __init__(self):
        super().__init__(datefmt="%Y-%m-%d %H:%M:%S")

    def format(self, record):
        icon, color, badge = LEVELS.get(record.levelno, LEVELS[logging.INFO])
        scope = "Salty" if record.name == "__main__" else record.name

        title, *details = clean(record.getMessage()).split("\n")
        if record.exc_info and record.exc_info[1]:
            details += describe_exception(record.exc_info[1])
        elif record.levelno >= logging.WARNING:
            details.append(
                f"{DIM}registrado en{RESET} {CYAN}{os.path.basename(record.pathname)}:{record.lineno}{RESET}"
            )

        header = (
            f"{DIM}[{self.formatTime(record, self.datefmt)}]{RESET} {color}{icon}{RESET} "
            f"{badge} {scope} {RESET} {color}{title}{RESET}"
        )
        last = len(details) - 1
        return "\n".join(
            [header]
            + [f"  {DIM}{'└' if i == last else '│'}{RESET} {line}" for i, line in enumerate(details)]
        )


def is_useful(record):
    """Hides the separators and the reconnections, which were half of the file."""
    message = clean(record.getMessage())
    if SEPARATOR.match(message):
        return False

    return not (record.name == "discord.gateway" and "successfully RESUMED" in message)
