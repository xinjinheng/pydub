import logging
import time
import threading
import os
from functools import wraps
from collections import defaultdict
from .exceptions import PydubException

# Configure logging
logger = logging.getLogger('pydub')
logger.setLevel(logging.INFO)

# Create console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# Create formatter and add it to the handler
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
console_handler.setFormatter(formatter)

# Add the handler to the logger
if not logger.handlers:
    logger.addHandler(console_handler)

# Performance metrics storage
_metrics = defaultdict(list)
_metrics_lock = threading.Lock()

# Event hooks
_event_hooks = defaultdict(list)
_event_hooks_lock = threading.Lock()

# Debug mode flag
_debug_mode = False


def set_debug_mode(enabled):
    """Enable or disable debug mode"""
    global _debug_mode
    _debug_mode = enabled
    if enabled:
        logger.setLevel(logging.DEBUG)
        console_handler.setLevel(logging.DEBUG)
    else:
        logger.setLevel(logging.INFO)
        console_handler.setLevel(logging.INFO)


def is_debug_mode():
    """Check if debug mode is enabled"""
    return _debug_mode


def log_debug(message, **kwargs):
    """Log a debug message"""
    if _debug_mode:
        if kwargs:
            message += "\n" + "\n".join([f"  {k}: {v}" for k, v in kwargs.items()])
        logger.debug(message)


def log_info(message, **kwargs):
    """Log an info message"""
    if kwargs:
        message += "\n" + "\n".join([f"  {k}: {v}" for k, v in kwargs.items()])
    logger.info(message)


def log_warning(message, **kwargs):
    """Log a warning message"""
    if kwargs:
        message += "\n" + "\n".join([f"  {k}: {v}" for k, v in kwargs.items()])
    logger.warning(message)


def log_error(message, exception=None, **kwargs):
    """Log an error message"""
    if kwargs:
        message += "\n" + "\n".join([f"  {k}: {v}" for k, v in kwargs.items()])
    if exception:
        logger.error(f"{message}\nException: {exception}")
    else:
        logger.error(message)


def log_fatal(message, exception=None, **kwargs):
    """Log a fatal error message"""
    if kwargs:
        message += "\n" + "\n".join([f"  {k}: {v}" for k, v in kwargs.items()])
    if exception:
        logger.critical(f"{message}\nException: {exception}")
    else:
        logger.critical(message)


def log_exception(exception, context=None):
    """Log an exception with context"""
    if isinstance(exception, PydubException):
        message = f"{type(exception).__name__}: {exception}"
        if exception.context:
            context = {**(context or {}), **exception.context}
    else:
        message = f"{type(exception).__name__}: {exception}"
    
    log_error(message, exception=exception, **(context or {}))

def track_performance(operation_name):
    """
    Decorator to track performance of operations
    
    Args:
        operation_name (str): Name of the operation to track
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            result = None
            error = None
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                error = e
                raise
            finally:
                end_time = time.time()
                duration = end_time - start_time
                
                # Record metrics
                with _metrics_lock:
                    _metrics[operation_name].append({
                        'timestamp': start_time,
                        'duration': duration,
                        'success': error is None,
                        'error': str(error) if error else None
                    })
                
                # Log performance
                if error:
                    log_warning(
                        f"Operation {operation_name} failed",
                        duration=f"{duration:.3f}s",
                        error=str(error)
                    )
                else:
                    log_debug(
                        f"Operation {operation_name} completed",
                        duration=f"{duration:.3f}s"
                    )
        return wrapper
    return decorator

def get_performance_metrics(operation_name=None):
    """
    Get performance metrics for operations
    
    Args:
        operation_name (str): Optional operation name to filter by
        
    Returns:
        dict: Performance metrics
    """
    with _metrics_lock:
        if operation_name:
            return {operation_name: _metrics.get(operation_name, [])}
        return dict(_metrics)

def clear_performance_metrics():
    """Clear all performance metrics"""
    with _metrics_lock:
        _metrics.clear()
def add_event_hook(event_type, callback):
    """
    Add an event hook callback
    
    Args:
        event_type (str): Type of event (e.g., 'error', 'progress', 'warning')
        callback (callable): Function to call when event occurs
    """
    with _event_hooks_lock:
        _event_hooks[event_type].append(callback)

def remove_event_hook(event_type, callback):
    """
    Remove an event hook callback
    
    Args:
        event_type (str): Type of event
        callback (callable): Callback function to remove
    """
    with _event_hooks_lock:
        if event_type in _event_hooks:
            try:
                _event_hooks[event_type].remove(callback)
            except ValueError:
                pass
def trigger_event(event_type, **kwargs):
    """
    Trigger an event and notify all registered callbacks
    
    Args:
        event_type (str): Type of event
        **kwargs: Event data
    """
    with _event_hooks_lock:
        callbacks = _event_hooks.get(event_type, [])
    
    for callback in callbacks:
        try:
            callback(event_type, **kwargs)
        except Exception as e:
            log_error(f"Error in event callback for {event_type}", exception=e)
def log_ffmpeg_command(command, **kwargs):
    """Log an FFmpeg command"""
    if _debug_mode:
        command_str = " ".join(command)
        log_debug(f"Executing FFmpeg command: {command_str}", **kwargs)
def log_ffmpeg_output(stdout, stderr, **kwargs):
    """Log FFmpeg command output"""
    if _debug_mode:
        if stdout:
            log_debug("FFmpeg stdout:", output=stdout.decode('utf-8', errors='replace'))
        if stderr:
            log_debug("FFmpeg stderr:", output=stderr.decode('utf-8', errors='replace'))
def log_ffmpeg_error(command, error_code, output, **kwargs):
    """Log an FFmpeg command error"""
    command_str = " ".join(command)
    error_message = f"FFmpeg command failed with code {error_code}"
    
    log_error(
        error_message,
        command=command_str,
        output=output[:1000] if output else "No output",
        **kwargs
    )
def log_operation_progress(operation, current, total, message=None):
    """Log operation progress"""
    progress = (current / total) * 100 if total > 0 else 0
    log_info(
        f"{operation} progress: {progress:.1f}%",
        current=current,
        total=total,
        message=message
    )
    trigger_event('progress', operation=operation, current=current, total=total, progress=progress, message=message)
def log_file_operation(file_path, operation, **kwargs):
    """Log a file operation"""
    file_name = os.path.basename(file_path)
    file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
    
    log_info(
        f"{operation} file: {file_name}",
        file_path=file_path,
        file_size=f"{file_size / (1024 * 1024):.2f}MB",
        **kwargs
    )
def log_memory_usage(operation=None):
    """Log current memory usage"""
    try:
        import psutil
        process = psutil.Process()
        memory_info = process.memory_info()
        
        log_debug(
            f"Memory usage",
            operation=operation,
            rss=f"{memory_info.rss / (1024 * 1024):.2f}MB",
            vms=f"{memory_info.vms / (1024 * 1024):.2f}MB",
            percent=f"{process.memory_percent():.1f}%"
        )
    except ImportError:
        log_debug("psutil not available, cannot log memory usage")
    except Exception as e:
        log_debug(f"Error logging memory usage: {e}")
def log_system_info():
    """Log system information"""
    import platform
    import sys
    
    log_info(
        "System information",
        platform=platform.platform(),
        python_version=sys.version,
        cpu_count=os.cpu_count(),
        os_name=os.name
    )
def setup_logging(level=logging.INFO, log_file=None):
    """
    Configure logging settings
    
    Args:
        level (int): Logging level (e.g., logging.DEBUG, logging.INFO)
        log_file (str): Optional file to log to
    """
    # Remove existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Set logging level
    logger.setLevel(level)
    
    # Create console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Create file handler if requested
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
def get_logger():
    """Get the logger instance"""
    return logger

# Initialize with basic configuration
setup_logging()