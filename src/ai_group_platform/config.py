"""Typed environment configuration and secret references."""
from dataclasses import dataclass, field
from typing import Mapping
import re

class ConfigurationError(ValueError):
    pass

_NAME = re.compile(r"^[A-Z][A-Z0-9_]*$")

@dataclass(frozen=True, slots=True)
class SecretRef:
    env_name: str
    def __post_init__(self):
        if not _NAME.fullmatch(self.env_name):
            raise ConfigurationError("invalid secret reference name")
    def resolve(self, environ: Mapping[str, str]) -> str:
        value = environ.get(self.env_name)
        if not value:
            raise ConfigurationError(f"required secret unavailable: {self.env_name}")
        return value
    def __repr__(self):
        return f"SecretRef(env_name={self.env_name!r}, value=<redacted>)"

@dataclass(frozen=True, slots=True)
class EnvironmentConfig:
    environ: Mapping[str, str] = field(repr=False)
    prefix: str = "AI_GROUP_"
    def __post_init__(self):
        if not self.prefix.endswith("_") or not _NAME.fullmatch(self.prefix[:-1]):
            raise ConfigurationError("prefix must be uppercase snake case ending in underscore")
    def _name(self, key: str) -> str:
        key = key.upper()
        if not _NAME.fullmatch(key):
            raise ConfigurationError("invalid configuration key")
        return self.prefix + key
    def get(self, key: str, default=None):
        return self.environ.get(self._name(key), default)
    def require(self, key: str) -> str:
        value = self.get(key)
        if value is None or value == "":
            raise ConfigurationError(f"required configuration unavailable: {self._name(key)}")
        return value
    def get_bool(self, key: str, default=False) -> bool:
        value = self.get(key)
        if value is None: return default
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes", "on"}: return True
        if normalized in {"0", "false", "no", "off"}: return False
        raise ConfigurationError(f"invalid boolean configuration: {self._name(key)}")
    def get_int(self, key: str, default: int, *, minimum=None, maximum=None) -> int:
        value = self.get(key)
        try: result = default if value is None else int(value, 10)
        except (TypeError, ValueError) as exc:
            raise ConfigurationError(f"invalid integer configuration: {self._name(key)}") from exc
        if minimum is not None and result < minimum: raise ConfigurationError("configuration below minimum")
        if maximum is not None and result > maximum: raise ConfigurationError("configuration above maximum")
        return result
    def secret_ref(self, key: str) -> SecretRef:
        return SecretRef(self.require(key))
