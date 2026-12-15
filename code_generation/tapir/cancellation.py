"""Identify partial reads from Tapir's response envelopes, including shared result unions."""

from pathlib import Path


def has_cancelled_flag(schema: dict) -> bool:
    """Interactive cancellations have ordinary booleans instead of this shared flag."""
    return schema.get("properties", {}).get("cancelled", {}).get("$ref") == "#/$defs/CancelledFlag"


def cancellable_commands(commands: list[str], definitions: dict) -> frozenset[str]:
    def accepts_partial_response(node: dict, seen: frozenset[str]) -> bool:
        if has_cancelled_flag(node):
            flag = definitions["CancelledFlag"]
            if flag.get("type") != "boolean" or flag.get("enum") != [True] or "cancelled" in node.get("required", []):
                raise ValueError("Review changed Tapir CancelledFlag semantics")
            return True
        ref = node.get("$ref")
        if ref and ref.startswith("#/$defs/") and ref not in seen:
            if accepts_partial_response(definitions[ref.removeprefix("#/$defs/")], seen | {ref}):
                return True
        # A nested item can be cancelled without cancelling the command.
        return any(
            accepts_partial_response(branch, seen)
            for keyword in ("oneOf", "anyOf", "allOf")
            for branch in node.get(keyword, [])
        )

    return frozenset(
        name for name in commands if accepts_partial_response(definitions.get(f"{name}Result", {}), frozenset())
    )


def write_cancellable_commands(commands: list[str], definitions: dict, output: Path) -> None:
    names = sorted(cancellable_commands(commands, definitions))
    items = "".join(f'        "{name}",\n' for name in names)
    output.write_text(
        "# Generated from Tapir response schemas. Do not edit directly.\n"
        f"CANCELLABLE_TAPIR_COMMANDS = frozenset(\n    (\n{items}    )\n)\n",
        encoding="utf-8",
    )
