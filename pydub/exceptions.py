class PydubException(Exception):
    """
    Base class for any Pydub exception
    
    Attributes:
        message (str): The main error message
        details (dict): Additional context information about the error
    """
    
    def __init__(self, message, **kwargs):
        super().__init__(message)
        self.message = message
        self.details = kwargs
    
    def __str__(self):
        base_msg = f"{self.__class__.__name__}: {self.message}"
        if self.details:
            details_str = ", ".join(f"{k}={v}" for k, v in self.details.items())
            base_msg += f" ({details_str})"
        return base_msg


class TooManyMissingFrames(PydubException):
    """
    Raised when too many audio frames are missing during processing.
    """
    pass


class InvalidDuration(PydubException):
    """
    Raised when an invalid duration value is provided.
    """
    pass


class InvalidTag(PydubException):
    """
    Raised when an invalid audio tag is encountered or provided.
    """
    pass


class InvalidID3TagVersion(PydubException):
    """
    Raised when an invalid ID3 tag version is encountered.
    """
    pass


class CouldntDecodeError(PydubException):
    """
    Raised when audio decoding fails.
    
    Attributes:
        file_path (str): Path to the file that failed to decode (if applicable)
        codec (str): Codec that was used for decoding (if applicable)
        error_code (int): Error code returned by the decoder (if applicable)
    """
    pass


class CouldntEncodeError(PydubException):
    """
    Raised when audio encoding fails.
    
    Attributes:
        codec (str): Codec that was used for encoding (if applicable)
        error_code (int): Error code returned by the encoder (if applicable)
    """
    pass


class MissingAudioParameter(PydubException):
    """
    Raised when a required audio parameter is missing.
    
    Attributes:
        parameter (str): Name of the missing parameter
    """
    pass


class FileFormatError(PydubException):
    """
    Raised when the audio file format is not recognized or supported.
    
    Attributes:
        file_path (str): Path to the file with unsupported format (if applicable)
        format (str): File format that was not recognized (if applicable)
    """
    pass


class CodecNotSupportedError(PydubException):
    """
    Raised when the requested codec is not supported by FFmpeg/avconv.
    
    Attributes:
        codec (str): Name of the codec that is not supported
        operation (str): Operation that was being performed (e.g., "encode", "decode")
    """
    pass


class ResourceLimitExceededError(PydubException):
    """
    Raised when a resource limit is exceeded (e.g., memory, time).
    
    Attributes:
        resource_type (str): Type of resource that exceeded the limit (e.g., "memory", "time")
        limit (int or float): The limit that was exceeded
        actual (int or float): The actual value that exceeded the limit (if applicable)
    """
    pass


class NetworkTimeoutError(PydubException):
    """
    Raised when a network operation times out (e.g., downloading audio).
    
    Attributes:
        timeout (int or float): The timeout value that was exceeded (in seconds)
        url (str): URL that was being accessed when the timeout occurred (if applicable)
    """
    pass


class TempFileCleanupError(PydubException):
    """
    Raised when temporary file cleanup fails.
    
    Attributes:
        file_path (str): Path to the temporary file that failed to clean up
        error (str): The underlying error that caused the cleanup to fail
    """
    pass


class AudioFileCorruptionError(PydubException):
    """
    Raised when an audio file is found to be corrupted.
    
    Attributes:
        file_path (str): Path to the corrupted audio file
        reason (str): Reason why the file is considered corrupted (if applicable)
    """
    pass


class OperationTimeoutError(PydubException):
    """
    Raised when an audio processing operation exceeds its time limit.
    
    Attributes:
        operation (str): Type of operation that timed out (e.g., "decode", "encode", "effect")
        timeout (int or float): The timeout value that was exceeded (in seconds)
        file_path (str): Path to the file being processed when the timeout occurred (if applicable)
    """
    pass