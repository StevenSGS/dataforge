"""Container engine detection and image management."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass

from dataforge.log import get_logger

log = get_logger("dataforge.engine.docker")

CANDIDATES = ("docker", "podman")

PENTAHO_IMAGE = "basisti/pentaho-pdi:latest"
PENTAHO_HOME = "/opt/data-integration"


@dataclass
class Engine:
    name: str
    binary: str

    def run(
        self, args: list[str], check: bool = False, timeout: int = 600
    ) -> subprocess.CompletedProcess:
        cmd = [self.binary, *args]
        log.debug("ejecutando: %s", " ".join(cmd))
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=check)


def detect(force: str | None = None) -> Engine | None:
    """Return the first engine that answers, not merely the first one installed."""
    order = (force,) if force else CANDIDATES
    for name in order:
        binary = shutil.which(name)
        if binary is None:
            continue
        try:
            probe = subprocess.run([binary, "info"], capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if probe.returncode == 0:
            return Engine(name=name, binary=binary)
    return None


def has_image(engine: Engine, image: str) -> bool:
    result = engine.run(["images", "--format", "{{.Repository}}:{{.Tag}}"])
    if result.returncode != 0:
        return False
    wanted = image if ":" in image else f"{image}:latest"
    return any(line.strip() == wanted for line in result.stdout.splitlines())


def pull_image(engine: Engine, image: str) -> bool:
    log.info("descargando imagen %s con %s", image, engine.name)
    result = engine.run(["pull", image], timeout=3600)
    if result.returncode != 0:
        log.error("no se pudo descargar %s: %s", image, result.stderr.strip()[:400])
        return False
    return True


def ensure_image(engine: Engine, image: str) -> bool:
    if has_image(engine, image):
        return True
    return pull_image(engine, image)


def running_containers(engine: Engine) -> list[str]:
    result = engine.run(["ps", "--format", "{{.Names}}"])
    if result.returncode != 0:
        return []
    return [n.strip() for n in result.stdout.splitlines() if n.strip()]
