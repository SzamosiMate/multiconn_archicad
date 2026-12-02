"""Describe the generated API to Griffe without importing the library."""

import re

from griffe import Class, ExprName, Extension, Function, Module


def normalize_generated_docstring(value: str) -> str:
    """Undo formatter wrapping in typed entry headers, preserving descriptions."""
    lines = value.splitlines()
    output = []
    section = None
    index = 0
    while index < len(lines):
        line = lines[index]
        if line in {"Args:", "Returns:"}:
            section = line
        elif line and not line.startswith(" "):
            section = None
        elif section == "Args:" and re.match(r"^    \w+(?: |$)", line):
            while index + 1 < len(lines) and lines[index + 1].startswith("        "):
                # Ruff may wrap before the opening parenthesis or within a union.
                needs_type = "(" not in line and lines[index + 1].lstrip().startswith("(")
                open_type = line.count("(") > line.count(")")
                if not (needs_type or open_type):
                    break
                index += 1
                line += " " + lines[index].strip()
            if re.fullmatch(r"    \w+ \([^\n]+\)", line):
                line += ":"
        elif section == "Returns:" and re.match(r"^    \S", line):
            while ":" not in line and index + 1 < len(lines) and lines[index + 1].startswith("        "):
                index += 1
                line += " " + lines[index].strip()
            if re.fullmatch(r"    [\w.\[\], |]+", line):
                line += ":"
        output.append(line)
        index += 1
    return "\n".join(output)


class ReferenceExtension(Extension):
    def on_package(self, *, pkg: Module, **kwargs):
        if pkg.path != "multiconn_archicad":
            return

        # APIModel's runtime bases are configured mixins plus BaseModel. Static
        # extraction cannot follow *_bases; expose its Pydantic base to Griffe.
        base = pkg["models.base.APIModel"]
        base.bases = [ExprName("BaseModel", parent=base.parent)]
        self._normalize_parameters(pkg)

    def _normalize_parameters(self, obj):
        if isinstance(obj, Function) and obj.docstring and ".clients.unified_api." in obj.path:
            # Generated Args entries without descriptions omit the trailing
            # colon. Keep the description empty, but make the entry parseable.
            obj.docstring.value = normalize_generated_docstring(obj.docstring.value)
        elif isinstance(obj, (Class, Module)):
            if isinstance(obj, Class) and any(
                getattr(base, "canonical_path", str(base)) in {"enum.Enum", "enum.IntEnum", "enum.StrEnum"}
                for base in obj.bases
            ):
                obj.extra["mkdocstrings"]["template"] = "compact_enum.html.jinja"
            for member in obj.members.values():
                if not member.is_alias:
                    self._normalize_parameters(member)
