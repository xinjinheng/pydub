"""
Pydub logging utilities with enhanced logging, performance metrics, and debugging support.
"""
import logging
import time
import os
from functools import wraps

# 配置日志记录器
converter_logger = logging.getLogger("pydub.converter")
performance_logger = logging.getLogger("pydub.performance")
debug_logger = logging.getLogger("pydub.debug")

# 设置默认日志级别
converter_logger.setLevel(logging.INFO)
performance_logger.setLevel(logging.INFO)
debug_logger.setLevel(logging.WARNING)

# 添加控制台处理器
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
))

converter_logger.addHandler(console_handler)
performance_logger.addHandler(console_handler)
debug_logger.addHandler(console_handler)


def log_conversion(conversion_command):
    """记录转换命令"""
    converter_logger.debug("Executing conversion command: %s", repr(conversion_command))
    
    # 提取命令类型（解码或编码）
    if any(arg in conversion_command for arg in ["-i", "-decode"]):
        command_type = "decode"
    else:
        command_type = "encode"
    
    converter_logger.info("Starting %s operation", command_type)


def log_subprocess_output(output):
    """记录子进程输出"""
    if output:
        for line in output.rstrip().splitlines():
            converter_logger.debug('subprocess output: %s', line.rstrip())


def log_performance_metric(metric_name, value, unit="seconds"):
    """记录性能指标"""
    performance_logger.info("%s: %.4f %s", metric_name, value, unit)


def debug_mode(enabled=True):
    """启用或禁用调试模式"""
    if enabled:
        debug_logger.setLevel(logging.DEBUG)
        converter_logger.setLevel(logging.DEBUG)
        performance_logger.setLevel(logging.DEBUG)
        debug_logger.debug("Debug mode enabled")
    else:
        debug_logger.setLevel(logging.WARNING)
        converter_logger.setLevel(logging.INFO)
        performance_logger.setLevel(logging.INFO)
        debug_logger.debug("Debug mode disabled")


def timed_operation(operation_name):
    """装饰器，用于测量操作的执行时间"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            result = func(*args, **kwargs)
            end_time = time.time()
            
            # 记录操作时间
            operation_time = end_time - start_time
            log_performance_metric(operation_name, operation_time)
            
            # 调试日志
            debug_logger.debug("%s completed in %.4f seconds", operation_name, operation_time)
            
            return result
        return wrapper
    return decorator


def log_event(event_name, **kwargs):
    """记录事件和相关参数"""
    event_data = ", ".join(["%s=%s" % (key, value) for key, value in kwargs.items()])
    debug_logger.debug("Event: %s, Data: %s", event_name, event_data)


def configure_logging(log_level=logging.INFO, log_file=None):
    """配置全局日志记录"""
    # 设置根日志级别
    logging.root.setLevel(log_level)
    
    # 添加文件处理器（如果指定）
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        
        # 为所有日志记录器添加文件处理器
        logging.root.addHandler(file_handler)
        converter_logger.addHandler(file_handler)
        performance_logger.addHandler(file_handler)
        debug_logger.addHandler(file_handler)

# 初始化时启用调试模式（可选）
# debug_mode(True)
# configure_logging(log_level=logging.DEBUG, log_file="pydub.log")
