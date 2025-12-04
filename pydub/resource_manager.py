import threading
import queue
import os
import tempfile
from contextlib import contextmanager
from .exceptions import ResourceLimitExceededError

# 默认配置
DEFAULT_MAX_CONCURRENT_JOBS = 4
DEFAULT_CHUNK_SIZE = 1024 * 1024 * 10  # 10MB
MAX_AUDIO_FILE_MEMORY = 1024 * 1024 * 100  # 100MB


class ResourcePool:
    """线程安全的资源池管理"""
    
    def __init__(self, max_concurrent_jobs=DEFAULT_MAX_CONCURRENT_JOBS):
        self.max_concurrent_jobs = max_concurrent_jobs
        self.semaphore = threading.Semaphore(max_concurrent_jobs)
        self.lock = threading.Lock()
        self.active_jobs = 0
        self.job_queue = queue.Queue()
        
    @contextmanager
    def acquire_resource(self, timeout=None):
        """获取资源锁"""
        acquired = self.semaphore.acquire(timeout=timeout)
        if not acquired:
            raise ResourceLimitExceededError(
                "Timeout waiting for available resource in pool",
                context={"max_concurrent_jobs": self.max_concurrent_jobs}
            )
        
        try:
            with self.lock:
                self.active_jobs += 1
            yield
        finally:
            with self.lock:
                self.active_jobs -= 1
            self.semaphore.release()
    
    def get_active_jobs(self):
        """获取当前活跃任务数"""
        with self.lock:
            return self.active_jobs
    
    def get_queue_size(self):
        """获取队列大小"""
        return self.job_queue.qsize()


# 全局资源池实例
global_resource_pool = ResourcePool()


def get_resource_pool():
    """获取全局资源池实例"""
    return global_resource_pool


def configure_resource_pool(max_concurrent_jobs=DEFAULT_MAX_CONCURRENT_JOBS):
    """配置全局资源池"""
    global global_resource_pool
    global_resource_pool = ResourcePool(max_concurrent_jobs)


class ChunkProcessor:
    """大文件分块处理器"""
    
    def __init__(self, file_path, chunk_size=DEFAULT_CHUNK_SIZE):
        self.file_path = file_path
        self.chunk_size = chunk_size
        self.file_size = os.path.getsize(file_path)
        self.num_chunks = (self.file_size + chunk_size - 1) // chunk_size
        
    def get_total_chunks(self):
        """获取总块数"""
        return self.num_chunks
    
    def get_chunk(self, chunk_index):
        """获取指定块的内容"""
        if chunk_index < 0 or chunk_index >= self.num_chunks:
            raise IndexError(f"Chunk index {chunk_index} out of range (0-{self.num_chunks-1})")
        
        start = chunk_index * self.chunk_size
        end = min(start + self.chunk_size, self.file_size)
        
        with open(self.file_path, 'rb') as f:
            f.seek(start)
            return f.read(end - start)
    
    def process_chunks(self, processor_func, progress_callback=None):
        """处理所有块"""
        results = []
        for i in range(self.num_chunks):
            chunk = self.get_chunk(i)
            result = processor_func(chunk, i)
            results.append(result)
            
            if progress_callback:
                progress_callback(i + 1, self.num_chunks)
        
        return results


@contextmanager
def managed_temp_file(suffix='', prefix='tmp', dir=None, delete=True):
    """管理临时文件的上下文管理器"""
    temp_file = tempfile.NamedTemporaryFile(suffix=suffix, prefix=prefix, dir=dir, delete=delete)
    try:
        yield temp_file
    finally:
        if not delete:
            try:
                os.unlink(temp_file.name)
            except OSError:
                pass


def is_large_file(file_path, threshold=MAX_AUDIO_FILE_MEMORY):
    """检查文件是否为大文件"""
    return os.path.getsize(file_path) > threshold


def estimate_memory_usage(audio_segment):
    """估算音频段的内存使用"""
    if hasattr(audio_segment, '_data'):
        return len(audio_segment._data)
    return 0


def optimize_memory_usage(audio_segment, max_memory=MAX_AUDIO_FILE_MEMORY):
    """优化音频段的内存使用"""
    memory_usage = estimate_memory_usage(audio_segment)
    
    if memory_usage > max_memory:
        # 如果内存使用超过限制，考虑分块处理或其他优化
        raise ResourceLimitExceededError(
            "Audio segment exceeds maximum memory limit",
            context={"memory_usage": memory_usage, "max_memory": max_memory}
        )
    
    return audio_segment


# 进度跟踪工具
class ProgressTracker:
    """进度跟踪器"""
    
    def __init__(self, total_steps):
        self.total_steps = total_steps
        self.current_step = 0
        self.lock = threading.Lock()
        self.callbacks = []
    
    def add_callback(self, callback):
        """添加进度回调"""
        self.callbacks.append(callback)
    
    def update(self, steps=1):
        """更新进度"""
        with self.lock:
            self.current_step += steps
            progress = min(self.current_step / self.total_steps, 1.0)
            
            for callback in self.callbacks:
                try:
                    callback(progress, self.current_step, self.total_steps)
                except Exception:
                    # 忽略回调中的异常
                    pass
    
    def get_progress(self):
        """获取当前进度"""
        with self.lock:
            return min(self.current_step / self.total_steps, 1.0)
    
    def is_complete(self):
        """检查是否完成"""
        with self.lock:
            return self.current_step >= self.total_steps
