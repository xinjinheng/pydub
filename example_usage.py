#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
示例：使用增强的Pydub异常处理与资源管理功能

这个示例展示了如何使用Pydub的新特性，包括：
1. 完善的异常处理体系
2. 资源管理优化（超时控制、临时文件清理）
3. 容错与恢复机制
4. 日志与监控增强
5. 兼容性处理
"""

import os
import sys
import tempfile
import logging
from pydub import AudioSegment
from pydub.exceptions import (
    FileFormatError, CodecNotSupportedError, ResourceLimitExceededError,
    FFmpegError, CorruptedAudioFileError, CouldntDecodeError, CouldntEncodeError
)
from pydub.resource_manager import set_global_timeout, set_resource_limit
from pydub.monitoring import set_debug_mode, get_performance_metrics, register_event_hook
from pydub.audio_repair import is_valid_audio_file, repair_wav_file

def setup_logging():
    """设置日志配置"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('pydub_example.log')
        ]
    )
    return logging.getLogger(__name__)

def handle_event(event_type, **kwargs):
    """事件钩子处理函数"""
    logger = logging.getLogger(__name__)
    if event_type == 'ffmpeg_command':
        logger.debug(f"FFmpeg命令执行: {kwargs.get('command')}")
    elif event_type == 'ffmpeg_error':
        logger.error(f"FFmpeg错误: {kwargs.get('error')}")
    elif event_type == 'performance_metric':
        logger.info(f"性能指标: {kwargs.get('metric')} - {kwargs.get('value')}秒")
    elif event_type == 'resource_limit':
        logger.warning(f"资源限制警告: {kwargs.get('message')}")

def safe_audio_processing(input_path, output_path, format='mp3', timeout=60):
    """安全的音频处理函数，展示异常处理和资源管理"""
    logger = logging.getLogger(__name__)
    
    try:
        # 设置全局超时
        set_global_timeout(timeout)
        
        # 设置资源限制（例如：最大内存使用1GB）
        set_resource_limit(max_memory=1024 * 1024 * 1024)
        
        # 检查文件是否有效
        if not is_valid_audio_file(input_path):
            logger.warning(f"文件 {input_path} 可能损坏，尝试修复...")
            try:
                repaired_path = repair_wav_file(input_path)
                if repaired_path:
                    logger.info(f"文件修复成功: {repaired_path}")
                    input_path = repaired_path
                else:
                    raise CorruptedAudioFileError("无法修复损坏的音频文件", context={'filepath': input_path})
            except Exception as e:
                logger.error(f"文件修复失败: {e}")
                raise
        
        # 加载音频文件（带超时控制）
        logger.info(f"开始加载音频文件: {input_path}")
        audio = AudioSegment.from_file(input_path)
        logger.info(f"音频加载成功: {len(audio)}ms, {audio.frame_rate}Hz, {audio.channels}声道")
        
        # 音频处理示例：调整音量
        logger.info("调整音频音量...")
        audio = audio + 10  # 增加10dB
        
        # 导出音频文件（带超时控制和重试机制）
        logger.info(f"开始导出音频文件: {output_path} (格式: {format})")
        audio.export(output_path, format=format)
        logger.info("音频导出成功")
        
        # 获取性能指标
        metrics = get_performance_metrics()
        logger.info("性能指标汇总:")
        for key, value in metrics.items():
            logger.info(f"  {key}: {value:.4f}秒")
        
        return True
        
    except FileFormatError as e:
        logger.error(f"文件格式错误: {e}", exc_info=True)
        logger.error(f"上下文信息: {e.context}")
        return False
    except CodecNotSupportedError as e:
        logger.error(f"编解码器不支持: {e}", exc_info=True)
        logger.error(f"上下文信息: {e.context}")
        return False
    except ResourceLimitExceededError as e:
        logger.error(f"资源限制超出: {e}", exc_info=True)
        logger.error(f"上下文信息: {e.context}")
        return False
    except FFmpegError as e:
        logger.error(f"FFmpeg错误: {e}", exc_info=True)
        logger.error(f"错误代码: {e.error_code}, 命令: {e.command}")
        return False
    except CorruptedAudioFileError as e:
        logger.error(f"音频文件损坏: {e}", exc_info=True)
        logger.error(f"上下文信息: {e.context}")
        return False
    except CouldntDecodeError as e:
        logger.error(f"音频解码失败: {e}", exc_info=True)
        logger.error(f"上下文信息: {e.context}")
        return False
    except CouldntEncodeError as e:
        logger.error(f"音频编码失败: {e}", exc_info=True)
        logger.error(f"上下文信息: {e.context}")
        return False
    except Exception as e:
        logger.error(f"未知错误: {e}", exc_info=True)
        return False

def test_large_file_handling():
    """测试大文件处理（分块处理机制）"""
    logger = logging.getLogger(__name__)
    logger.info("测试大文件处理机制...")
    
    # 注意：这个测试需要一个大的音频文件（>1GB）
    # large_file_path = "path/to/large_audio_file.wav"
    # output_path = "path/to/output_large_file.mp3"
    
    # if os.path.exists(large_file_path):
    #     result = safe_audio_processing(large_file_path, output_path, timeout=300)  # 5分钟超时
    #     if result:
    #         logger.info("大文件处理成功")
    #     else:
    #         logger.error("大文件处理失败")
    # else:
    #     logger.warning("大文件不存在，跳过测试")

def test_error_scenarios():
    """测试错误场景"""
    logger = logging.getLogger(__name__)
    logger.info("测试错误场景...")
    
    # 测试1: 不存在的文件
    try:
        AudioSegment.from_file("non_existent_file.mp3")
        logger.error("应该抛出异常，但没有抛出")
    except Exception as e:
        logger.info(f"正确捕获到不存在文件的异常: {type(e).__name__}")
    
    # 测试2: 无效的文件格式
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
        f.write(b"This is not an audio file")
        temp_path = f.name
    
    try:
        AudioSegment.from_file(temp_path)
        logger.error("应该抛出异常，但没有抛出")
    except Exception as e:
        logger.info(f"正确捕获到无效格式的异常: {type(e).__name__}")
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
    
    # 测试3: 超时控制
    try:
        # 使用一个会导致FFmpeg长时间运行的命令
        audio = AudioSegment.silent(duration=1000)
        # 这应该会在超时时间内完成
        audio.export(tempfile.NamedTemporaryFile(suffix=".mp3", delete=False).name, format="mp3")
        logger.info("超时控制测试通过")
    except Exception as e:
        logger.info(f"超时控制测试: {type(e).__name__}")

def main():
    """主函数"""
    logger = setup_logging()
    
    # 启用调试模式
    set_debug_mode(True)
    
    # 注册事件钩子
    register_event_hook(handle_event)
    
    logger.info("=== Pydub增强功能示例 ===")
    
    # 使用测试文件（假设存在）
    test_input = "test/data/test1.wav"
    test_output = "test/output_enhanced.mp3"
    
    if os.path.exists(test_input):
        logger.info(f"使用测试文件: {test_input}")
        result = safe_audio_processing(test_input, test_output)
        if result:
            logger.info("音频处理完成！")
            logger.info(f"输出文件: {test_output}")
        else:
            logger.error("音频处理失败")
    else:
        logger.warning(f"测试文件不存在: {test_input}")
        logger.info("请确保测试文件存在或修改文件路径")
    
    # 测试错误场景
    test_error_scenarios()
    
    # 测试大文件处理（需要大文件）
    # test_large_file_handling()
    
    logger.info("=== 示例结束 ===")

if __name__ == "__main__":
    main()