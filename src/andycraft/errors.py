class AndyCraftError(Exception):
    """Base class for expected user-facing AndyCraft errors."""


class ConfigurationError(AndyCraftError):
    """Raised when canonical/project configuration is invalid."""


class SafetyError(AndyCraftError):
    """Raised when a requested file operation is outside AndyCraft-owned paths."""
