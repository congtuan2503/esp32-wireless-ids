"""Load and validate bundled version 1.0 data contracts without network access."""

import json
from importlib.resources import files
from typing import Any, Literal

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

SchemaName = Literal["telemetry", "security-alert", "received-event"]
_FILENAMES: dict[SchemaName, str] = {
    "telemetry": "telemetry-v1.schema.json",
    "security-alert": "security-alert-v1.schema.json",
    "received-event": "received-event-v1.schema.json",
}


def load_schema(name: SchemaName) -> dict[str, Any]:
    """Read a known bundled schema; unknown names raise ValueError.

    Resource, JSON decoding, and schema errors propagate to the caller. They
    indicate a broken installation/contract, rather than invalid telemetry.
    """
    if name not in _FILENAMES:
        raise ValueError("Unknown bundled schema name")
    content = files(__package__).joinpath(_FILENAMES[name]).read_text(encoding="utf-8")
    return json.loads(content)


def validator_for(name: SchemaName) -> Draft202012Validator:
    """Build a validator with active format checking and local-only references.

    validate(instance) raises jsonschema.ValidationError on invalid input.
    Do not log the exception text: it can contain the rejected instance.
    """
    schema = load_schema(name)
    registry: Registry = Registry()
    for schema_name in _FILENAMES:
        document = load_schema(schema_name)
        Draft202012Validator.check_schema(document)
        registry = registry.with_resource(document["$id"], Resource.from_contents(document))
    return Draft202012Validator(schema, registry=registry, format_checker=FormatChecker())
