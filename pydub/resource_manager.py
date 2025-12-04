import os
import tempfile
import threading
import weakref
from contextlib import contextmanager
from .exceptions import (
    TempFileCleanupError,
    ResourceLimitExceededError,
)


# 全局资源限制配置
RESOURCE_LIMITS = {
    'max_memory_per_file': 1024 * 1024 * 1024,  # 1GB
    'default_timeout': 30,  # 30秒
    'max_concurrent_operations': 4,  # 最多4个并发操作
}


class ResourceManager:
    """
    资源管理器，用于管理音频处理过程中的各种资源
    """
    
    def __init__(self):
        self.temp_files = weakref.WeakSet()
        self.operation_semaphore = threading.Semaphore(
            RESOURCE_LIMITS['max_concurrent_operations']
        )
        
    @contextmanager
    def temporary_file(self, suffix=None, prefix=None, dir=None):
        """
        创建一个临时文件，并确保在任何情况下都能清理它。
        
        Args:
            suffix: 临时文件的后缀
            prefix: 临时文件的前缀
            dir: 临时文件的目录
        
        Yields:
            临时文件的路径
        
        Raises:
            TempFileCleanupError: 当临时文件清理失败时
        """
        fd, path = tempfile.mkstemp(suffix=suffix, prefix=prefix, dir=dir)
        os.close(fd)  # 关闭文件描述符，让用户自己打开和关闭文件
        
        self.temp_files.add(path)
        
        try:
            yield path
        finally:
            # 确保临时文件被删除
            if os.path.exists(path):
                try:
                    os.unlink(path)
                    self.temp_files.discard(path)
                except OSError as e:
                    raise TempFileCleanupError(
                        f"Failed to cleanup temporary file: {path}",
                        file_path=path,
                        error=str(e)
                    ) from e

    @contextmanager
    def temporary_directory(self, suffix=None, prefix=None, dir=None):
        """
        创建一个临时目录，并确保在任何情况下都能清理它。
        
        Args:
            suffix: 临时目录的后缀
            prefix: 临时目录的前缀
            dir: 临时目录的目录
        
        Yields:
            临时目录的路径
        
        Raises:
            TempFileCleanupError: 当临时目录清理失败时
        """
        path = tempfile.mkdtemp(suffix=suffix, prefix=prefix, dir=dir)
        
        self.temp_files.add(path)
        
        try:
            yield path
        finally:
            # 确保临时目录被删除
            if os.path.exists(path):
                try:
                    import shutil
                    shutil.rmtree(path)
                    self.temp_files.discard(path)
                except OSError as e:
                    raise TempFileCleanupError(
                        f"Failed to cleanup temporary directory: {path}",
                        file_path=path,
                        error=str(e)
                    ) from e
    
    @contextmanager
    def limited_memory(self, file_path):
        """
        检查文件大小是否超过内存限制，如果超过则引发异常。
        
        Args:
            file_path: 要检查的文件路径
        
        Raises:
            ResourceLimitExceededError: 当文件大小超过内存限制时
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        file_size = os.path.getsize(file_path)
        max_memory = RESOURCE_LIMITS['max_memory_per_file']
        
        if file_size > max_memory:
            raise ResourceLimitExceededError(
                f"File size exceeds memory limit: {file_size} bytes > {max_memory} bytes",
                resource_type="memory",
                limit=max_memory,
                actual=file_size,
                file_path=file_path
            )
        
        yield
    
    @contextmanager
    def operation_slot(self):
        """
        获取一个操作槽位，用于控制并发操作的数量。
        """
        with self.operation_semaphore:
            yield
    
    def cleanup_all_temp_files(self):
        """
        清理所有临时文件和目录。
        """
        for path in list(self.temp_files):
            if os.path.exists(path):
                try:
                    if os.path.isdir(path):
                        import shutil
                        shutil.rmtree(path)
                    else:
                        os.unlink(path)
                    
                    self.temp_files.discard(path)
                except OSError:
                    # 忽略清理失败的文件，可能已经被删除
                    pass


# 创建全局资源管理器实例
resource_manager = ResourceManager()


# 导出常用的上下文管理器，方便用户直接使用
temporary_file = resource_manager.temporary_file
temporary_directory = resource_manager.temporary_directory
limited_memory = resource_manager.limited_memory
operation_slot = resource_manager.operation_slot


def cleanup_all_temp_files():
    """
    清理所有临时文件和目录。
    """
    resource_manager.cleanup_all_temp_files()


# 程序退出时清理所有临时文件
import atexit
atexit.register(cleanup_all_temp_files)