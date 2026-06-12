from enum import Enum


class AlarmSeverity(str, Enum):
    CRITICAL = "CRITICAL"
    MAJOR = "MAJOR"
    MINOR = "MINOR"
    WARNING = "WARNING"
    INFO = "INFO"
    CLEARED = "CLEARED"


class NocPriority(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"
    INFO = "INFO"
    RESOLVED = "RESOLVED"


class IncidentStatus(str, Enum):
    NEW = "NEW"
    CORRELATED = "CORRELATED"
    INVESTIGATING = "INVESTIGATING"
    IDENTIFIED = "IDENTIFIED"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"
