# Configure Python data models

The default models ignore unknown fields. This lets a newer Tapir or Archicad
response include extra data without breaking an older script.

You can change model behavior at application startup. For example, forbid unknown
input fields to catch spelling mistakes or make records immutable.
This affects generated Python data models, not the Archicad model.

## Configure before importing models or clients

Run this setup before importing `UnifiedApi`, `MultiConn`, or model classes.
Those imports can load and lock the model configuration. Restart the Python
process to try a different configuration.

```python
from multiconn_archicad.models.config import configure
from multiconn_archicad.models.mixins import ForbidExtrasMixin, StripWhitespaceMixin

configure(ForbidExtrasMixin, StripWhitespaceMixin)

from multiconn_archicad.models.tapir.types import Coordinate2D

point = Coordinate2D(x=1.0, y=2.0)
print(point.model_dump())
```

Example output:

```text
{'x': 1.0, 'y': 2.0}
```

Calling `configure()` after model classes have loaded raises `RuntimeError`.
Settings apply in this order: baseline defaults, supplied mixins, then overrides
on concrete models. A model explicitly permitting extra fields keeps that policy.

## Choose a mixin

A **mixin** adds behavior to many classes. Here, it lets you apply a common
validation or serialization rule across the generated models.

| Mixin | Effect |
| --- | --- |
| `ForbidExtrasMixin` | Rejects unexpected fields. Useful for validating user or AI-generated inputs. |
| `ContextualForbidExtrasMixin` | Rejects unexpected fields unless validation context requests a bypass. |
| `StrictMixin` | Disables automatic type conversion, such as a numeric string becoming a number. |
| `FrozenMixin` | Prevents field reassignment. Hashability still depends on the contained values. |
| `StripWhitespaceMixin` | Strips surrounding whitespace from incoming string fields. |
| `OmitDefaultsMixin` | Makes ordinary dumps omit values equal to defaults. |

Strict input checking can also reject future response fields. Decide whether
your application needs that policy before applying it globally.

## Allow extra fields for one validation

With `ContextualForbidExtrasMixin`, you can request a lenient read. Run this
alternative configuration in a fresh Python process:

```python
from multiconn_archicad.models.config import configure
from multiconn_archicad.models.mixins import ContextualForbidExtrasMixin

configure(ContextualForbidExtrasMixin)

from multiconn_archicad.models.tapir.types import Coordinate2D

data = Coordinate2D.model_validate(
    {"x": 1.0, "y": 2.0, "futureField": "extra data"},
    context={"ignore_extra_keys": True},
)
```

The context bypass belongs to this mixin; it does not disable
`ForbidExtrasMixin` or `StrictMixin`.

## Add your own behavior

You can supply a Pydantic `BaseModel` subclass to `configure()` too. This example
adds a helper for producing a readable log entry. Run it in a fresh process:

```python
from pydantic import BaseModel
from multiconn_archicad.models.config import configure


class LogRecordMixin(BaseModel):
    def as_log_record(self) -> dict:
        return {"record_type": type(self).__name__, "data": self.model_dump(mode="json")}


configure(LogRecordMixin)

from multiconn_archicad.models.tapir.types import Coordinate2D

print(Coordinate2D(x=1.0, y=2.0).as_log_record())
```

Custom behavior applies across the model catalog. Keep it independent of live
connections, UI state, and project-specific data.

## Understand default omission

Generated commands already omit optional fields equal to Python defaults.
`OmitDefaultsMixin` applies default exclusion to ordinary model dumps too;
it is not needed to enable the generated request policy.

Required direct Literal defaults stay in payloads. Default factories follow
Pydantic's comparison behavior. This is a serialization policy, not capability
negotiation with the installed add-on. Use the core client when you need to
send an exact value that a generated request would omit.
