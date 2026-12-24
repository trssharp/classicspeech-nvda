"""Read upstream NVDA source on CI interpreters predating Python 3.14."""
import ast
import re


def parse_nvda(source):
    """Parenthesize only PEP 758 exception lists rejected by the host parser."""
    lines = source.splitlines(keepends=True)
    while True:
        try:
            return ast.parse(source)
        except SyntaxError as error:
            if error.msg != "multiple exception types must be parenthesized" or not error.lineno:
                raise
            index = error.lineno - 1
            line, count = re.subn(
                r"^([ \t]*except )([\w.]+(?:, *[\w.]+)+):", r"\1(\2):", lines[index],
            )
            if not count:
                raise
            lines[index] = line
            source = "".join(lines)
