"""Keep model output as data when it reaches HTML, SQL, shell, and URL sinks."""
from dataclasses import dataclass
import html
import json
from urllib.parse import quote

ALLOWED_COMMANDS = {"git", "python3"}


@dataclass(frozen=True)
class ShellInvocation:
    argv: tuple

    def display(self):
        return " ".join(repr(part) for part in self.argv)


def html_text(value):
    return html.escape(str(value), quote=True)


def url_segment(value):
    return quote(str(value), safe="")


def parameterized_search(username):
    return "SELECT id, username FROM users WHERE username = ?", (str(username),)


def command_argv(program, *arguments):
    if program not in ALLOWED_COMMANDS:
        raise ValueError("command not allowlisted")
    values = tuple(str(arg) for arg in arguments)
    if any("\0" in value for value in values):
        raise ValueError("NUL is not valid in an argument")
    return ShellInvocation((program, *values))


def parse_structured(text):
    try:
        value = json.loads(text)
    except (TypeError, ValueError) as error:
        raise ValueError("invalid JSON") from error
    if not isinstance(value, dict):
        raise ValueError("object required")
    if set(value) != {"recipient", "subject"}:
        raise ValueError("unexpected fields")
    if not all(isinstance(value[key], str) for key in value):
        raise ValueError("fields must be strings")
    return value


if __name__ == "__main__":
    untrusted = '"><img src=x onerror=alert(1)>'
    print("HTML:", html_text(untrusted))
    print("URL:", url_segment(untrusted))
    print("SQL:", parameterized_search("alice' OR 1=1 --"))
    invocation = command_argv("git", "status", untrusted)
    print("Command argv:", invocation.display())
