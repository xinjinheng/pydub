import os
import sys
import subprocess
import threading
import tempfile
import shutil
import time
from contextlib import contextmanager
from functools import wraps
from .exceptions import ResourceLimitExceededError, FFmpegError, ProgressInterruptedError

# Global configuration
DEFAULT_TIMEOUT = 30  # Default timeout in seconds for FFmpeg/avconv commands
MAX_FILE_SIZE = 1 * 1024 * 1024 * 1024  # 1GB limit for single file processing
MAX_CONCURRENT_PROCESSES = 4  # Maximum number of concurrent FFmpeg processes
DEBUG_MODE = False  # Debug mode flag

# Resource pool for managing concurrent processes
_process_semaphore = threading.Semaphore(MAX_CONCURRENT_PROCESSES)

# Thread-local storage for progress tracking
_thread_local = threading.local()


def set_debug_mode(enabled):
    """Enable or disable debug mode"""
    global DEBUG_MODE
    DEBUG_MODE = enabled


def set_max_concurrent_processes(max_processes):
    """Set maximum number of concurrent FFmpeg processes"""
    global MAX_CONCURRENT_PROCESSES, _process_semaphore
    MAX_CONCURRENT_PROCESSES = max_processes
    _process_semaphore = threading.Semaphore(max_processes)


def set_default_timeout(timeout):
    """Set default timeout for FFmpeg/avconv commands"""
    global DEFAULT_TIMEOUT
    DEFAULT_TIMEOUT = timeout


def set_max_file_size(max_size):
    """Set maximum file size for single file processing"""
    global MAX_FILE_SIZE
    MAX_FILE_SIZE = max_size


@contextmanager
def temporary_directory(prefix="pydub_", suffix="", dir=None):
    """Context manager for temporary directories that are automatically cleaned up"""
    temp_dir = tempfile.mkdtemp(prefix=prefix, suffix=suffix, dir=dir)
    try:
        yield temp_dir
    finally:
        try:
            shutil.rmtree(temp_dir)
        except (OSError, IOError):
            # Ignore cleanup errors to avoid masking original exceptions
            pass


@contextmanager
def temporary_file(suffix="", prefix="pydub_", dir=None, delete=True):
    """Context manager for temporary files that are automatically cleaned up"""
    with tempfile.NamedTemporaryFile(suffix=suffix, prefix=prefix, dir=dir, delete=False) as f:
        temp_file = f.name
    try:
        yield temp_file
    finally:
        if delete and os.path.exists(temp_file):
            try:
                os.unlink(temp_file)
            except (OSError, IOError):
                # Ignore cleanup errors to avoid masking original exceptions
                pass


def _timeout_handler(process, timeout):
    """Handler for process timeout"""
    time.sleep(timeout)
    if process.poll() is None:
        try:
            process.terminate()
            time.sleep(2)
            if process.poll() is None:
                process.kill()
        except (OSError, IOError):
            pass


def run_ffmpeg_command(command, timeout=DEFAULT_TIMEOUT, context=None):
    """
    Run an FFmpeg/avconv command with timeout and resource management
    
    Args:
        command (list): FFmpeg command as a list of strings
        timeout (int): Timeout in seconds
        context (dict): Additional context for error reporting
        
    Returns:
        tuple: (stdout, stderr) from the command
        
    Raises:
        FFmpegError: If the command fails
        ResourceLimitExceededError: If the command times out
    """
    if DEBUG_MODE:
        print(f"Running FFmpeg command: {' '.join(command)}")
    
    # Acquire semaphore to limit concurrent processes
    with _process_semaphore:
        try:
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=False
            )
            
            # Start timeout thread
            timeout_thread = threading.Thread(
                target=_timeout_handler,
                args=(process, timeout),
                daemon=True
            )
            timeout_thread.start()
            
            # Wait for process to complete
            stdout, stderr = process.communicate()
            
            # Check if timeout occurred
            if timeout_thread.is_alive():
                timeout_thread.join(timeout=1)
            
            if process.returncode == -9 or process.returncode == -15:  # Killed or terminated
                raise ResourceLimitExceededError(
                    "FFmpeg command timed out",
                    context={**(context or {}), "command": command, "timeout": timeout}
                )
            
            if process.returncode != 0:
                stdout_str = stdout.decode('utf-8', errors='replace') if stdout else ""
                stderr_str = stderr.decode('utf-8', errors='replace') if stderr else ""
                
                raise FFmpegError(
                    "FFmpeg command failed",
                    command=command,
                    error_code=process.returncode,
                    output=f"STDOUT: {stdout_str}\nSTDERR: {stderr_str}",
                    context=context
                )
            
            return stdout, stderr
            
        except (OSError, IOError) as e:
            raise FFmpegError(
                f"Failed to execute FFmpeg command: {e}",
                command=command,
                context=context
            )


def check_file_size(file_path, max_size=MAX_FILE_SIZE):
    """
    Check if file size exceeds the maximum limit
    
    Args:
        file_path (str): Path to the file
        max_size (int): Maximum allowed file size in bytes
        
    Returns:
        bool: True if file is within limit, False otherwise
    """
    if not os.path.exists(file_path):
        return True
    
    file_size = os.path.getsize(file_path)
    return file_size <= max_size


def get_file_size(file_path):
    """Get file size in bytes"""
    if not os.path.exists(file_path):
        return 0
    return os.path.getsize(file_path)


def is_large_file(file_path, threshold=MAX_FILE_SIZE):
    """Check if file is larger than the threshold"""
    return get_file_size(file_path) > threshold


@contextmanager
def progress_tracker(total_steps=100):
    """
    Context manager for tracking progress of long-running operations
    
    Args:
        total_steps (int): Total number of steps for the operation
    """
    _thread_local.progress = {
        'current': 0,
        'total': total_steps,
        'interrupted': False,
        'start_time': time.time()
    }
    
    try:
        yield _thread_local.progress
    finally:
        del _thread_local.progress


def update_progress(step, message=None):
    """
    Update progress of the current operation
    
    Args:
        step (int): Current step number
        message (str): Optional progress message
    """
    if hasattr(_thread_local, 'progress'):
        _thread_local.progress['current'] = step
        if message:
            _thread_local.progress['message'] = message

def interrupt_progress():
    """Interrupt the current progress-tracking operation"""
    if hasattr(_thread_local, 'progress'):
        _thread_local.progress['interrupted'] = True

def check_progress_interrupted():
    """Check if the current operation has been interrupted"""
    if hasattr(_thread_local, 'progress'):
        if _thread_local.progress.get('interrupted', False):
            raise ProgressInterruptedError(
                "Operation was interrupted",
                context={
                    'current_step': _thread_local.progress.get('current', 0),
                    'total_steps': _thread_local.progress.get('total', 0),
                    'elapsed_time': time.time() - _thread_local.progress.get('start_time', time.time())
                }
            )

def retry_on_temporary_error(max_retries=3, retry_delay=1):
    """
    Decorator to retry functions on temporary errors
    
    Args:
        max_retries (int): Maximum number of retries
        retry_delay (int): Delay between retries in seconds
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    # Check if this is a temporary error that should be retried
                    if isinstance(e, (IOError, OSError)) and "temporary" in str(e).lower():
                        if attempt < max_retries - 1:
                            time.sleep(retry_delay)
                            continue
                    raise
            # If we've exhausted all retries, raise the last exception
            raise last_exception
        return wrapper
    return decorator


class ResourcePool:
    """Thread-safe resource pool for managing system resources"""
    
    def __init__(self, max_resources=MAX_CONCURRENT_PROCESSES):
        self._semaphore = threading.Semaphore(max_resources)
        self._max_resources = max_resources
        self._available = max_resources
        self._lock = threading.Lock()
    
    def acquire(self, timeout=None):
        """Acquire a resource from the pool"""
        if self._semaphore.acquire(timeout=timeout):
            with self._lock:
                self._available -= 1
            return True
        return False
    
    def release(self):
        """Release a resource back to the pool"""
        with self._lock:
            self._available += 1
        self._semaphore.release()
    
    def available(self):
        """Get number of available resources"""
        with self._lock:
            return self._available
    
    def size(self):
        """Get total pool size"""
        return self._max_resources
    
    @contextmanager
    def resource(self, timeout=None):
        """Context manager for acquiring and releasing resources"""
        if not self.acquire(timeout=timeout):
            raise ResourceLimitExceededError(
                "Could not acquire resource from pool",
                context={"pool_size": self._max_resources, "available": self.available()}
            )
        try:
            yield
        finally:
            self.release()


# Global resource pool instance
_resource_pool = ResourcePool()

def get_resource_pool():
    """Get the global resource pool instance"""
    return _resource_pool


def initialize_resource_manager(config=None):
    """
    Initialize the resource manager with configuration
    
    Args:
        config (dict): Configuration dictionary
    """
    if config is None:
        config = {}
    
    if 'debug_mode' in config:
        set_debug_mode(config['debug_mode'])
    
    if 'max_concurrent_processes' in config:
        set_max_concurrent_processes(config['max_concurrent_processes'])
    
    if 'default_timeout' in config:
        set_default_timeout(config['default_timeout'])
    
    if 'max_file_size' in config:
        set_max_file_size(config['max_file_size'])


# Cleanup function for atexit
def _cleanup():
    """Cleanup function to be called on exit"""
    # No specific cleanup needed for now
    pass


# Register cleanup function
import atexit
atexit.register(_cleanup)