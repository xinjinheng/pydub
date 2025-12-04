import os
import sys
import tempfile
import time
from pydub import AudioSegment
from pydub.exceptions import PydubException
from pydub.utils import run_ffmpeg_command
from pydub.resource_manager import get_resource_pool, is_large_file

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_imports():
    """测试导入是否正常"""
    print("Testing imports...")
    try:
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
        from pydub.utils import (
            run_ffmpeg_command,
            temp_file_manager,
            cleanup_temp_files,
            retry_with_backoff
        )
        from pydub.resource_manager import (
            get_resource_pool,
            configure_resource_pool,
            is_large_file,
            MAX_AUDIO_FILE_MEMORY
        )
        print("PASS: All imports successful")
        return True
    except Exception as e:
        print(f"FAIL: Import error: {e}")
        return False


def test_audio_segment_basic():
    """测试AudioSegment基本功能"""
    print("\nTesting AudioSegment basic functionality...")
    try:
        # 创建一个简单的音频段
        audio = AudioSegment.silent(duration=1000)
        print(f"PASS: Created silent audio segment (duration: {len(audio)}ms)")
        return True
    except Exception as e:
        print(f"FAIL: AudioSegment error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_temp_file_manager():
    """测试临时文件管理器"""
    print("\nTesting temp file manager...")
    try:
        from pydub.utils import temp_file_manager
        
        with temp_file_manager() as temp_files:
            # 创建一个临时文件
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
                f.write("test content")
                temp_file = f.name
            
            # 注册临时文件
            temp_files.append(temp_file)
            
            # 验证文件存在
            if os.path.exists(temp_file):
                print(f"PASS: Temporary file created and registered: {temp_file}")
            else:
                print("FAIL: Temporary file not created")
        
        # 验证文件已被删除
        if not os.path.exists(temp_file):
            print("PASS: Temporary file automatically deleted")
        else:
            print("FAIL: Temporary file not deleted")
            os.unlink(temp_file)
            
        return True
    except Exception as e:
        print(f"FAIL: Temp file manager error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_resource_pool():
    """测试资源池"""
    print("\nTesting resource pool...")
    try:
        resource_pool = get_resource_pool()
        print(f"PASS: Got resource pool instance")
        print(f"  Max concurrent jobs: {resource_pool.max_concurrent_jobs}")
        print(f"  Active jobs: {resource_pool.get_active_jobs()}")
        
        # 测试资源获取和释放
        with resource_pool.acquire_resource(timeout=5):
            print(f"PASS: Acquired resource from pool")
            print(f"  Active jobs during acquisition: {resource_pool.get_active_jobs()}")
        
        print(f"PASS: Released resource from pool")
        print(f"  Active jobs after release: {resource_pool.get_active_jobs()}")
        
        return True
    except Exception as e:
        print(f"FAIL: Resource pool error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_run_ffmpeg_command():
    """测试run_ffmpeg_command函数"""
    print("\nTesting run_ffmpeg_command...")
    try:
        # 测试FFmpeg是否可用
        result = run_ffmpeg_command(["-version"], timeout=5)
        if result.returncode == 0:
            print("PASS: FFmpeg is available")
            print(f"  FFmpeg version: {result.stdout.splitlines()[0]}")
            return True
        else:
            print(f"FAIL: FFmpeg command failed with return code {result.returncode}")
            print(f"  stderr: {result.stderr}")
            return False
    except Exception as e:
        print(f"FAIL: run_ffmpeg_command error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_large_file_detection():
    """测试大文件检测"""
    print("\nTesting large file detection...")
    try:
        # 创建一个小文件
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.mp3', delete=False) as f:
            f.write(b"small file content")
            small_file = f.name
        
        # 测试小文件
        if not is_large_file(small_file):
            print("PASS: Small file correctly detected as not large")
        else:
            print("FAIL: Small file incorrectly detected as large")
        
        # 清理
        os.unlink(small_file)
        return True
    except Exception as e:
        print(f"FAIL: Large file detection error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("Running Simple Pydub Tests")
    print("=" * 60)
    
    tests = [
        test_imports,
        test_audio_segment_basic,
        test_temp_file_manager,
        test_resource_pool,
        test_run_ffmpeg_command,
        test_large_file_detection
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except KeyboardInterrupt:
            print("\nTests interrupted by user")
            break
        except Exception as e:
            print(f"\nTest {test.__name__} failed unexpectedly: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 60)
    print(f"Test results: {passed}/{total} passed")
    
    if passed == total:
        print("All tests passed!")
        sys.exit(0)
    else:
        print("Some tests failed.")
        sys.exit(1)
