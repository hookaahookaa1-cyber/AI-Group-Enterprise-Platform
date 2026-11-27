"""Compatibility exports for the original Foundation services module.

New code should import the focused service modules directly.
"""

from .access_control import AccessController, OWNER_RESERVED_ACTIONS
from .registry_service import RegistryService
from .workforce_identity import IdentityLifecycleService
