"""Source subpackage: demo catalog and user-file sniffing."""

from dataforge.source.demos import Demo, DemoError, Query, list_demos, load_demo

__all__ = ["Demo", "DemoError", "Query", "list_demos", "load_demo"]
