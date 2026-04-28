"""Custom exceptions for robust error handling."""


class FrameworkError(Exception):
    """Base framework exception."""


class ConfigError(FrameworkError):
    """Raised when config loading/validation fails."""


class APIClientError(FrameworkError):
    """Raised for API-level failures."""


class DeviceClientError(FrameworkError):
    """Raised for hardware-client-level failures."""
