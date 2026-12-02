"""Describe the generated API to Griffe without importing the library."""

import re

from griffe import Class, ExprName, Extension, Function, Module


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
            lines = obj.docstring.value.splitlines()
            in_args = False
            for index, line in enumerate(lines):
                if line == "Args:":
                    in_args = True
                elif line and not line.startswith(" "):
                    in_args = False
                elif in_args and re.fullmatch(r"    \w+ \([^\n]+\)", line):
                    lines[index] = line + ":"
            obj.docstring.value = "\n".join(lines)
        elif isinstance(obj, (Class, Module)):
            if isinstance(obj, Class) and any(
                getattr(base, "canonical_path", str(base)) in {"enum.Enum", "enum.IntEnum", "enum.StrEnum"}
                for base in obj.bases
            ):
                obj.extra["mkdocstrings"]["template"] = "compact_enum.html.jinja"
            for member in obj.members.values():
                if not member.is_alias:
                    self._normalize_parameters(member)
