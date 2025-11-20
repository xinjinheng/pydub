class PydubException(Exception):
    """
    Base class for any Pydub exception
    """


class TooManyMissingFrames(PydubException):
    pass


class InvalidDuration(PydubException):
    pass


class InvalidTag(PydubException):
    pass


class InvalidID3TagVersion(PydubException):
    pass


class CouldntDecodeError(PydubException):
    pass


class CouldntEncodeError(PydubException):
    pass


class MissingAudioParameter(PydubException):
    pass


class ExternalCommandTimeoutError(PydubException):
    """
    Raised when an external command (like ffmpeg/avconv) times out
    """
    pass


class MissingDependencyError(PydubException):
    """
    Raised when a required external dependency (like ffmpeg/avconv) is missing
    """
    pass


class NetworkStreamError(PydubException):
    """
    Raised when there's an error handling a network stream
    """
    pass


class InvalidAudioSegmentError(PydubException):
    """
    Raised when operations are performed on an invalid (empty) audio segment
    """
    pass


class FileLockedError(PydubException):
    """
    Raised when trying to write to a file that is locked by another process
    """
    pass
