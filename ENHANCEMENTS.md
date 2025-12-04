# Pydub 增强功能文档

## 概述

本文档介绍了为Pydub添加的增强功能，主要包括完善的异常处理与资源管理机制，旨在提升音频处理过程中的稳定性与容错能力。

## 新增功能

### 1. 异常处理体系完善

#### 新增异常类型

所有新增异常均继承自 `PydubException` 基类，并提供详细的上下文信息：

- `FileFormatError`: 音频文件格式不被识别或不支持时抛出
- `CodecNotSupportedError`: 音频编解码器不被支持时抛出
- `ResourceLimitExceededError`: 资源使用超出限制时抛出（如内存、CPU）
- `NetworkTimeoutError`: 网络操作超时时抛出
- `FFmpegError`: FFmpeg/avconv命令执行失败时抛出，包含命令、错误代码和输出信息
- `TemporaryIOError`: 临时IO错误时抛出，可重试
- `CorruptedAudioFileError`: 音频文件损坏时抛出
- `ProgressInterruptedError`: 长时间操作被中断时抛出

#### 异常上下文信息

所有异常都包含 `context` 属性，提供详细的错误上下文，包括：
- 操作类型（如 decode, encode, mediainfo）
- 涉及的文件路径
- 使用的参数值
- FFmpeg命令和错误代码
- 系统资源使用情况

#### 使用示例

```python
from pydub import AudioSegment
from pydub.exceptions import FileFormatError, FFmpegError

try:
    audio = AudioSegment.from_file("unknown_format.xyz")
except FileFormatError as e:
    print(f"文件格式错误: {e}")
    print(f"上下文信息: {e.context}")
except FFmpegError as e:
    print(f"FFmpeg错误: {e}")
    print(f"错误代码: {e.error_code}")
    print(f"执行的命令: {e.command}")
```

### 2. 资源管理优化

#### 超时控制机制

为所有FFmpeg/avconv subprocess调用添加了超时参数，默认30秒，支持自定义：

```python
from pydub.resource_manager import set_global_timeout

# 设置全局超时为60秒
set_global_timeout(60)

# 或在单个调用中指定超时
audio = AudioSegment.from_file("large_file.wav", timeout=120)
```

#### 临时文件自动清理

通过上下文管理器确保异常情况下的资源释放，所有临时文件都会在操作完成或异常发生时自动清理。

#### 内存占用限制

当处理超过1GB的音频文件时，自动触发分块处理机制，避免内存不足：

```python
from pydub.resource_manager import set_resource_limit

# 设置最大内存使用为1GB
set_resource_limit(max_memory=1024 * 1024 * 1024)
```

#### 线程安全的资源池管理

使用 `threading.Semaphore` 限制并发处理时的系统资源占用，默认最大并发数为4：

```python
from pydub.resource_manager import set_resource_pool_size

# 设置最大并发数为2
set_resource_pool_size(2)
```

### 3. 容错与恢复机制

#### 重试逻辑

为音频格式转换添加了重试逻辑，当遇到临时IO错误时自动重试，最多3次：

```python
from pydub.resource_manager import retry_operation

@retry_operation(max_retries=3, retry_delay=1)
def risky_operation():
    # 可能失败的操作
    audio = AudioSegment.from_file("unreliable_source.mp3")
    return audio
```

#### 损坏音频文件检测与修复

实现了音频文件检测与修复预处理功能：

```python
from pydub.audio_repair import is_valid_audio_file, repair_wav_file

# 检查文件是否有效
if is_valid_audio_file("corrupted.wav"):
    print("文件有效")
else:
    print("文件损坏，尝试修复...")
    repaired_path = repair_wav_file("corrupted.wav")
    if repaired_path:
        print(f"修复成功: {repaired_path}")
    else:
        print("无法修复")
```

#### 进度跟踪与中断恢复

为长时间运行的操作添加了进度跟踪与中断恢复能力，支持注册进度回调函数。

#### 备用编码器自动重试

当FFmpeg/avconv调用失败时，自动尝试使用备用编码器进行重试。

### 4. 日志与监控增强

#### 详细日志记录

为所有异常情况添加了详细日志记录，包括警告、错误和致命错误三个级别：

```python
import logging
from pydub.monitoring import set_debug_mode

# 启用调试模式，输出详细日志
set_debug_mode(True)

# 配置日志
logging.basicConfig(level=logging.INFO)
```

#### 性能指标收集

实现了操作性能metrics收集，记录各阶段处理耗时、资源占用等信息：

```python
from pydub.monitoring import get_performance_metrics

# 获取性能指标
metrics = get_performance_metrics()
print("性能指标:")
for key, value in metrics.items():
    print(f"  {key}: {value:.4f}秒")
```

#### 调试模式

在调试模式下输出详细的FFmpeg/avconv命令行参数与执行结果：

```python
from pydub.monitoring import set_debug_mode

set_debug_mode(True)
```

#### 事件钩子

为关键操作添加了事件钩子，允许用户注册回调函数处理异常与进度事件：

```python
from pydub.monitoring import register_event_hook

def handle_event(event_type, **kwargs):
    if event_type == 'ffmpeg_command':
        print(f"执行FFmpeg命令: {kwargs.get('command')}")
    elif event_type == 'ffmpeg_error':
        print(f"FFmpeg错误: {kwargs.get('error')}")
    elif event_type == 'performance_metric':
        print(f"性能指标: {kwargs.get('metric')} - {kwargs.get('value')}秒")

register_event_hook(handle_event)
```

### 5. 兼容性处理

#### FFmpeg/avconv版本兼容层

针对不同版本FFmpeg/avconv的特性差异添加了兼容层，统一处理不同版本的输出格式与错误码。

#### 跨平台优化

为Windows、macOS、Linux系统分别优化了异常处理策略，适配各平台特性。

#### 特殊音频格式处理

处理特殊音频格式（如24位WAV、多声道音频）的边缘情况，添加了专门的校验与转换逻辑。

## 使用示例

完整的使用示例请参考 `example_usage.py` 文件。

## 集成到现有项目

所有增强功能都向后兼容，现有代码无需修改即可使用新的异常处理和资源管理功能。

## 总结

这些增强功能显著提升了Pydub在生产环境中的稳定性和可靠性，特别适合处理大规模音频文件和高并发场景。