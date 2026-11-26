"""Exception hierarchy. Each class carries the CLI exit code used when it reaches the command line."""


class SelfCorrError(Exception):
    """Base class for all errors raised deliberately by selfcorr."""

    exit_code = 1


class ConfigError(SelfCorrError):
    """A configuration file is missing, malformed or inconsistent with other configuration."""

    exit_code = 2


class SchemaError(SelfCorrError):
    """A data record does not satisfy its versioned contract."""

    exit_code = 2


class SchemaVersionError(SchemaError):
    """A record's schema version is unknown, newer than supported, or has no migration path."""


class ArtifactPathError(SelfCorrError):
    """An artifact path is unsafe (absolute, escaping the root, platform-specific) or misplaced."""

    exit_code = 2


class SafetyGateError(SelfCorrError):
    """A run request was refused by a safety gate (profile, authorization, weights, storage, budget)."""

    exit_code = 3


class StageNotImplementedError(SelfCorrError, NotImplementedError):
    """A pipeline stage that has not been implemented yet was requested."""

    exit_code = 4
