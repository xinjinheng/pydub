import unittest
import os
import sys
import tempfile
import shutil
import logging
from unittest.mock import patch, MagicMock

# 添加当前目录到Python路径以便导入pydub
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from pydub import AudioSegment
from pydub.exceptions import (
    FileFormatError, CodecNotSupportedError, ResourceLimitExceededError,
    NetworkTimeoutError, FFmpegError, TemporaryIOError, CorruptedAudioFileError,
    ProgressInterruptedError
)
from pydub.resource_manager import (
    run_ffmpeg_command, set_global_timeout, set_resource_limit,
    set_resource_pool_size, retry_operation
)
from pydub.monitoring import (
    set_debug_mode, get_performance_metrics, register_event_hook,
    unregister_event_hook
)
from pydub.audio_repair import is_valid_audio_file, repair_wav_file


class TestExceptions(unittest.TestCase):
    """测试异常处理功能"""
    
    def test_file_format_error(self):
        """测试文件格式错误异常"""
        with self.assertRaises(FileFormatError):
            AudioSegment.from_file("nonexistent_file.xyz")
    
    def test_ffmpeg_error(self):
        """测试FFmpeg错误异常"""
        with patch('pydub.utils.subprocess.Popen') as mock_popen:
            mock_process = MagicMock()
            mock_process.communicate.return_value = (b'', b'Error message')
            mock_process.returncode = 1
            mock_popen.return_value = mock_process
            
            with self.assertRaises(FFmpegError):
                run_ffmpeg_command(['ffmpeg', '-version'], timeout=10)
    
    def test_resource_limit_exceeded_error(self):
        """测试资源限制超出异常"""
        # 设置一个非常小的内存限制
        set_resource_limit(max_memory=1024)  # 1KB
        
        # 创建一个超过内存限制的音频段
        with self.assertRaises(ResourceLimitExceededError):
            AudioSegment.silent(duration=10000)  # 10秒静音应该超过1KB
    
    def test_exception_context(self):
        """测试异常上下文信息"""
        try:
            AudioSegment.from_file("nonexistent_file.mp3")
        except FileFormatError as e:
            self.assertIn("operation", e.context)
            self.assertIn("file_path", e.context)
            self.assertIn("parameters", e.context)


class TestResourceManagement(unittest.TestCase):
    """测试资源管理功能"""
    
    def test_timeout_mechanism(self):
        """测试超时机制"""
        set_global_timeout(1)
        
        with patch('pydub.utils.subprocess.Popen') as mock_popen:
            mock_process = MagicMock()
            mock_process.communicate.side_effect = TimeoutError("Timed out")
            mock_popen.return_value = mock_process
            
            with self.assertRaises(NetworkTimeoutError):
                run_ffmpeg_command(['ffmpeg', '-version'], timeout=1)
    
    def test_resource_pool(self):
        """测试资源池管理"""
        set_resource_pool_size(2)
        
        # 测试资源池是否限制了并发
        # 这里可以使用多线程测试，但为了简单起见，只测试设置是否生效
        # 实际并发测试需要更复杂的设置
    
    def test_temporary_file_cleanup(self):
        """测试临时文件自动清理"""
        # 创建一个临时目录用于测试
        test_dir = tempfile.mkdtemp()
        
        try:
            # 创建一个音频段并导出到临时文件
            audio = AudioSegment.silent(duration=1000)
            temp_file = os.path.join(test_dir, "temp.wav")
            audio.export(temp_file, format="wav")
            
            # 验证文件存在
            self.assertTrue(os.path.exists(temp_file))
            
            # 手动删除文件
            os.remove(temp_file)
            
        finally:
            # 清理临时目录
            shutil.rmtree(test_dir)


class TestFaultTolerance(unittest.TestCase):
    """测试容错与恢复机制"""
    
    def test_retry_operation(self):
        """测试重试逻辑"""
        attempts = 0
        
        @retry_operation(max_retries=3, retry_delay=0)
        def failing_operation():
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise TemporaryIOError("Temporary error")
            return "success"
        
        result = failing_operation()
        self.assertEqual(result, "success")
        self.assertEqual(attempts, 3)
    
    def test_retry_failure(self):
        """测试重试失败情况"""
        attempts = 0
        
        @retry_operation(max_retries=2, retry_delay=0)
        def always_failing():
            nonlocal attempts
            attempts += 1
            raise TemporaryIOError("Temporary error")
        
        with self.assertRaises(TemporaryIOError):
            always_failing()
        self.assertEqual(attempts, 2)


class TestMonitoring(unittest.TestCase):
    """测试日志与监控功能"""
    
    def test_performance_metrics(self):
        """测试性能指标收集"""
        # 重置性能指标
        from pydub.monitoring import _performance_metrics
        _performance_metrics.clear()
        
        # 执行一些操作
        audio = AudioSegment.silent(duration=1000)
        audio.export(os.devnull, format="wav")
        
        # 检查性能指标是否被收集
        metrics = get_performance_metrics()
        self.assertGreater(len(metrics), 0)
    
    def test_event_hook(self):
        """测试事件钩子"""
        events = []
        
        def event_handler(event_type, **kwargs):
            events.append((event_type, kwargs))
        
        register_event_hook(event_handler)
        
        try:
            # 执行一个会触发事件的操作
            audio = AudioSegment.silent(duration=1000)
            audio.export(os.devnull, format="wav")
            
            # 检查是否有事件被触发
            self.assertGreater(len(events), 0)
            
        finally:
            unregister_event_hook(event_handler)
    
    def test_debug_mode(self):
        """测试调试模式"""
        set_debug_mode(True)
        
        # 执行一个操作，检查是否有调试输出
        # 这里可以捕获日志输出进行验证
        audio = AudioSegment.silent(duration=1000)
        audio.export(os.devnull, format="wav")
        
        set_debug_mode(False)


class TestAudioRepair(unittest.TestCase):
    """测试音频修复功能"""
    
    def test_is_valid_audio_file(self):
        """测试音频文件有效性检查"""
        # 创建一个有效的WAV文件
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_file = f.name
        
        try:
            audio = AudioSegment.silent(duration=1000)
            audio.export(temp_file, format="wav")
            
            # 检查有效文件
            self.assertTrue(is_valid_audio_file(temp_file))
            
            # 检查无效文件
            self.assertFalse(is_valid_audio_file("nonexistent_file.wav"))
            
        finally:
            os.unlink(temp_file)
    
    def test_repair_wav_file(self):
        """测试WAV文件修复"""
        # 创建一个有效的WAV文件
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_file = f.name
        
        try:
            audio = AudioSegment.silent(duration=1000)
            audio.export(temp_file, format="wav")
            
            # 尝试修复有效文件（应该返回原文件）
            repaired_path = repair_wav_file(temp_file)
            self.assertEqual(repaired_path, temp_file)
            
        finally:
            os.unlink(temp_file)


class TestIntegration(unittest.TestCase):
    """测试集成功能"""
    
    def test_audio_segment_from_file(self):
        """测试AudioSegment.from_file方法的增强功能"""
        # 创建一个临时WAV文件
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_file = f.name
        
        try:
            audio = AudioSegment.silent(duration=1000)
            audio.export(temp_file, format="wav")
            
            # 测试正常加载
            loaded_audio = AudioSegment.from_file(temp_file)
            self.assertEqual(len(loaded_audio), 1000)
            
            # 测试超时参数
            loaded_audio = AudioSegment.from_file(temp_file, timeout=30)
            self.assertEqual(len(loaded_audio), 1000)
            
        finally:
            os.unlink(temp_file)
    
    def test_audio_segment_export(self):
        """测试AudioSegment.export方法的增强功能"""
        audio = AudioSegment.silent(duration=1000)
        
        # 测试导出到临时文件
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
            temp_file = f.name
        
        try:
            # 测试正常导出
            audio.export(temp_file, format="mp3")
            self.assertTrue(os.path.exists(temp_file))
            
            # 测试超时参数
            audio.export(temp_file, format="mp3", timeout=30)
            
        finally:
            os.unlink(temp_file)
    
    def test_large_file_handling(self):
        """测试大文件处理"""
        # 创建一个较大的音频段（但不会实际占用太多内存）
        audio = AudioSegment.silent(duration=5000)  # 5秒
        
        # 测试导出
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_file = f.name
        
        try:
            audio.export(temp_file, format="wav")
            self.assertTrue(os.path.exists(temp_file))
            
        finally:
            os.unlink(temp_file)


if __name__ == '__main__':
    # 配置日志
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # 运行测试
    unittest.main()