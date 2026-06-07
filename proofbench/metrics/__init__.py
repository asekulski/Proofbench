"""Metrics.

Like providers, every module here is imported on package load so the metrics
register themselves. To add a metric, drop a file in this folder, subclass
Metric, and decorate it with @register("metric", "your-name").
"""

from __future__ import annotations

import importlib
import pkgutil

for _module in pkgutil.iter_modules(__path__):
    importlib.import_module(f"{__name__}.{_module.name}")
