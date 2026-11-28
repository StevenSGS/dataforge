"""Engine subpackage: container detection, database adapters and the run profile."""

from dataforge.engine.docker import Engine, detect, ensure_image, has_image

__all__ = ["Engine", "detect", "ensure_image", "has_image"]
