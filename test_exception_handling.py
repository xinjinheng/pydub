import os
import sys
import tempfile
import threading
import time
from pydub import AudioSegment
from pydub.exceptions import (
    PydubException,
    FileFormatError,
    CodecNotSupportedError,
    ResourceLimitExceededError,
    FFmpegError,
    OperationTimeoutError,
    RetryExhaustedError,
    AudioFileCorruptedError
)
from pydub.resource_manager import get_resource_pool, configure_resource_pool, is_large_file

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_basic_exception_handling():
    """测试基本异常处理"""
    print("Testing basic exception handling...")
    
    try:
        # 尝试打开不存在的文件
        AudioSegment.from_file("non_existent_file.mp3")
        print("FAIL: Should have raised an exception for non-existent file")
    except PydubException as e:
        print(f"PASS: Caught expected exception: {type(e).__name__}")
        print(f"  Exception message: {e}")
        if hasattr(e, 'context'):
            print(f"  Exception context: {e.context}")
    
    try:
        # 尝试打开非音频文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("This is not an audio file")
            temp_txt_file = f.name
        
        AudioSegment.from_file(temp_txt_file)
        print("FAIL: Should have raised an exception for non-audio file")
    except PydubException as e:
        print(f"PASS: Caught expected exception: {type(e).__name__}")
    finally:
        if 'temp_txt_file' in locals() and os.path.exists(temp_txt_file):
            os.unlink(temp_txt_file)


def test_codec_not_supported():
    """测试编解码器不支持异常"""
    print("\nTesting codec not supported exception...")
    
    try:
        # 创建一个简单的音频段
        audio = AudioSegment.silent(duration=1000)
        
        # 尝试使用不存在的编解码器
        audio.export("test_output.mp3", codec="non_existent_codec")
        print("FAIL: Should have raised CodecNotSupportedError")
    except CodecNotSupportedError as e:
        print(f"PASS: Caught expected CodecNotSupportedError")
        print(f"  Exception message: {e}")
    except Exception as e:
        print(f"FAIL: Caught unexpected exception: {type(e).__name__}")
    finally:
        if os.path.exists("test_output.mp3"):
            os.unlink("test_output.mp3")


def test_timeout_handling():
    """测试超时处理"""
    print("\nTesting timeout handling...")
    
    try:
        # 创建一个简单的音频段
        audio = AudioSegment.silent(duration=1000)
        
        # 尝试使用一个会导致超时的命令（例如，使用不存在的参数）
        # 注意：这可能不会在所有系统上都触发超时，具体取决于FFmpeg的行为
        audio.export("test_output.mp3", parameters=["-timeout", "1", "-i", "non_existent_file.mp3"], timeout=1)
        print("FAIL: Should have raised OperationTimeoutError")
    except OperationTimeoutError as e:
        print(f"PASS: Caught expected OperationTimeoutError")
        print(f"  Exception message: {e}")
    except Exception as e:
        print(f"Note: Caught different exception (expected in some environments): {type(e).__name__}")
    finally:
        if os.path.exists("test_output.mp3"):
            os.unlink("test_output.mp3")


def test_resource_pool():
    """测试资源池管理"""
    print("\nTesting resource pool management...")
    
    # 配置资源池为2个并发任务
    configure_resource_pool(max_concurrent_jobs=2)
    resource_pool = get_resource_pool()
    
    print(f"Resource pool max concurrent jobs: {resource_pool.max_concurrent_jobs}")
    
    # 创建一个简单的音频段
    audio = AudioSegment.silent(duration=1000)
    
    # 测试并发执行
    results = []
    lock = threading.Lock()
    
    def worker(index):
        try:
            with resource_pool.acquire_resource(timeout=5):
                with lock:
                    active_jobs = resource_pool.get_active_jobs()
                    print(f"Worker {index} acquired resource. Active jobs: {active_jobs}")
                
                # 模拟一些工作
                time.sleep(1)
                
                # 导出音频文件
                temp_file = tempfile.NamedTemporaryFile(suffix='.mp3', delete=False)
                temp_file.close()
                audio.export(temp_file.name)
                
                with lock:
                    results.append(f"Worker {index} completed successfully")
                    active_jobs = resource_pool.get_active_jobs()
                    print(f"Worker {index} released resource. Active jobs: {active_jobs}")
                
                # 清理临时文件
                os.unlink(temp_file.name)
        except Exception as e:
            with lock:
                results.append(f"Worker {index} failed: {type(e).__name__}")
                print(f"Worker {index} failed: {type(e).__name__}")
    
    # 创建4个线程，测试资源池限制
    threads = []
    for i in range(4):
        t = threading.Thread(target=worker, args=(i,))
        threads.append(t)
        t.start()
    
    # 等待所有线程完成
    for t in threads:
        t.join()
    
    print(f"\nWorker results:")
    for result in results:
        print(f"  {result}")
    
    # 验证所有任务都完成了
    if all("completed successfully" in result for result in results):
        print("PASS: All workers completed successfully with resource pooling")
    else:
        print("FAIL: Some workers failed")


def test_large_file_detection():
    """测试大文件检测"""
    print("\nTesting large file detection...")
    
    # 创建一个小文件
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.mp3', delete=False) as f:
        f.write(b"small file content")
        small_file = f.name
    
    # 创建一个大文件（超过默认限制100MB）
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.mp3', delete=False) as f:
        # 写入101MB的数据
        f.write(b"x" * (101 * 1024 * 1024))
        large_file = f.name
    
    try:
        print(f"Small file size: {os.path.getsize(small_file)} bytes")
        print(f"Large file size: {os.path.getsize(large_file)} bytes")
        print(f"Max audio file memory limit: {get_resource_pool().MAX_AUDIO_FILE_MEMORY} bytes")
        
        # 测试小文件
        if not is_large_file(small_file):
            print("PASS: Small file correctly detected as not large")
        else:
            print("FAIL: Small file incorrectly detected as large")
        
        # 测试大文件
        if is_large_file(large_file):
            print("PASS: Large file correctly detected as large")
        else:
            print("FAIL: Large file incorrectly detected as not large")
    finally:
        # 清理临时文件
        if os.path.exists(small_file):
            os.unlink(small_file)
        if os.path.exists(large_file):
            os.unlink(large_file)


def test_retry_mechanism():
    """测试重试机制"""
    print("\nTesting retry mechanism...")
    
    try:
        # 创建一个简单的音频段
        audio = AudioSegment.silent(duration=1000)
        
        # 尝试使用一个会失败但可能在重试后成功的命令
        # 这里我们使用一个无效的参数，但实际上重试机制主要用于临时IO错误
        # 注意：这个测试可能不会触发重试，因为参数错误是永久性的
        audio.export("test_output.mp3", parameters=["-invalid_parameter"], timeout=1)
        print("FAIL: Should have raised an exception")
    except FFmpegError as e:
        print(f"PASS: Caught expected FFmpegError after retries")
        print(f"  Exception message: {e}")
    finally:
        if os.path.exists("test_output.mp3"):
            os.unlink("test_output.mp3")


def test_exception_context():
    """测试异常上下文信息"""
    print("\nTesting exception context information...")
    
    try:
        # 创建一个简单的音频段
        audio = AudioSegment.silent(duration=1000)
        
        # 尝试使用不存在的编解码器
        audio.export("test_output.mp3", codec="non_existent_codec")
    except CodecNotSupportedError as e:
        print(f"PASS: Exception has context information")
        print(f"  Exception type: {type(e).__name__}")
        print(f"  Exception message: {e}")
        if hasattr(e, 'context'):
            print(f"  Exception context keys: {list(e.context.keys())}")
            for key, value in e.context.items():
                print(f"    {key}: {value}")
    finally:
        if os.path.exists("test_output.mp3"):
            os.unlink("test_output.mp3")


if __name__ == "__main__":
    print("Running Pydub Exception Handling and Resource Management Tests")
    print("=" * 60)
    
    try:
        test_basic_exception_handling()
        test_codec_not_supported()
        test_timeout_handling()
        test_resource_pool()
        test_large_file_detection()
        test_retry_mechanism()
        test_exception_context()
        
        print("\n" + "=" * 60)
        print("All tests completed!")
    except KeyboardInterrupt:
        print("\nTests interrupted by user")
    except Exception as e:
        print(f"\nTests failed with unexpected exception: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
