class PydubException(Exception):
    """
    Base class for any Pydub exception
    """
    def __init__(self, message, context=None):
        super().__init__(message)
        self.context = context or {}

    def __str__(self):
        msg = super().__str__()
        if self.context:
            context_str = ", ".join(f"{k}={v}" for k, v in self.context.items())
            msg += f" (context: {context_str})"
        return msg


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
    """\Raised when the audio file format is not supported or invalid"""
    pass


class CodecNotSupportedError(PydubException):
    """\Raised when the requested codec is not supported"""
    pass


class ResourceLimitExceededError(PydubException):
    """\Raised when a resource limit is exceeded (e.g., memory, CPU)"""
    pass


class NetworkTimeoutError(PydubException):
    """\Raised when a network operation times out"""
    pass


class FFmpegError(PydubException):
    """\Raised when FFmpeg/avconv encounters an error"""
    def __init__(self, message, command=None, return_code=None, stderr=None, context=None):
        super().__init__(message, context)
        self.command = command
        self.return_code = return_code
        self.stderr = stderr

    def __str__(self):
        msg = super().__str__()
        if self.command:
            msg += f"\nCommand: {self.command}"
        if self.return_code is not None:
            msg += f"\nReturn Code: {self.return_code}"
        if self.stderr:
            msg += f"\nFFmpeg Error Output:\n{self.stderr}"
        return msg


class TempFileCleanupError(PydubException):
    """\Raised when temporary file cleanup fails"""
    pass


class AudioFileCorruptedError(PydubException):
    """\Raised when the audio file is corrupted and cannot be processed"""
    pass


class OperationTimeoutError(PydubException):
    """\Raised when an audio processing operation times out"""
    pass


class RetryExhaustedError(PydubException):
    """\Raised when all retry attempts for an operation have failed"""
    pass
