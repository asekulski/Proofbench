"""Model providers.

Importing this package imports every module inside it, so each provider's
`@register` decorator runs and the provider becomes available by name. Adding a
new provider is just a new file in this folder.
"""

from __future__ import annotations

import importlib
import pkgutil

for _module in pkgutil.iter_modules(__path__):
    importlib.import_module(f"{__name__}.{_module.name}")
