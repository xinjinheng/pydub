class PydubException(Exception):
    """
    Base class for any Pydub exception
    """
    def __init__(self, message, context=None):
        super().__init__(message)
        self.context = context or {}

    def __str__(self):
        if self.context:
            context_str = "\nContext: " + ", ".join([f"{k}={v}" for k, v in self.context.items()])
            return f"{super().__str__()}{context_str}"
        return super().__str__()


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


class FileFormatError(PydubException):
    """Raised when the audio file format is not recognized or supported"""
    pass


class CodecNotSupportedError(PydubException):
    """Raised when the audio codec is not supported"""
    pass


class ResourceLimitExceededError(PydubException):
    """Raised when a resource limit (memory, time, etc.) is exceeded"""
    pass


class NetworkTimeoutError(PydubException):
    """Raised when a network operation times out"""
    pass


class FFmpegError(PydubException):
    """Raised when FFmpeg/avconv command fails"""
    def __init__(self, message, command=None, error_code=None, output=None, context=None):
        super().__init__(message, context)
        self.command = command
        self.error_code = error_code
        self.output = output

    def __str__(self):
        base_str = super().__str__()
        if self.command:
            base_str += f"\nCommand: {self.command}"
        if self.error_code is not None:
            base_str += f"\nError Code: {self.error_code}"
        if self.output:
            base_str += f"\nOutput: {self.output[:500]}"  # Limit output to 500 chars
        return base_str


class TemporaryIOError(PydubException):
    """Raised for temporary IO errors that might be retried"""
    pass


class CorruptedAudioFileError(PydubException):
    """Raised when an audio file is corrupted"""
    pass


class ProgressInterruptedError(PydubException):
    """Raised when a long-running operation is interrupted"""
    pass
