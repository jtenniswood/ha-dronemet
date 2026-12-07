"""Test package with a lightweight fallback when Home Assistant is absent."""

import sys
from enum import StrEnum
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).parents[1]


class Platform(StrEnum):
    """Minimal platform enum used by the pure modules under test."""

    BINARY_SENSOR = "binary_sensor"
    SENSOR = "sensor"


try:
    import homeassistant.const  # noqa: F401
except ModuleNotFoundError:
    custom_components = ModuleType("custom_components")
    custom_components.__path__ = [str(ROOT / "custom_components")]
    sys.modules.setdefault("custom_components", custom_components)

    drone_met = ModuleType("custom_components.drone_met")
    drone_met.__path__ = [str(ROOT / "custom_components" / "drone_met")]
    sys.modules.setdefault("custom_components.drone_met", drone_met)

    homeassistant = ModuleType("homeassistant")
    homeassistant.__path__ = []
    homeassistant_const = ModuleType("homeassistant.const")
    homeassistant_const.Platform = Platform
    sys.modules.setdefault("homeassistant", homeassistant)
    sys.modules.setdefault("homeassistant.const", homeassistant_const)
