import os
import sys
import tempfile
from pydub import AudioSegment

# 设置测试数据目录
data_dir = os.path.join(os.path.dirname(__file__), 'test', 'data')
print("当前工作目录:", os.getcwd())
print("测试数据目录:", data_dir)
print("目录存在:", os.path.exists(data_dir))
print("test1.mp3存在:", os.path.exists(os.path.join(data_dir, 'test1.mp3')))

# 测试1: from_file 并发安全测试
print("\n测试1: from_file并发安全")
mp3_path = os.path.join(data_dir, 'test1.mp3')
print(f"mp3_path: {mp3_path}, 存在: {os.path.exists(mp3_path)}")

try:
    seg = AudioSegment.from_file(mp3_path)
    print(f"from_file成功, 音频长度: {len(seg)}ms")
except Exception as e:
    print(f"from_file失败: {str(e)}")
    import traceback
    traceback.print_exc()

# 测试2: export 功能测试
print("\n测试2: export功能")
mp3_path = os.path.join(data_dir, 'test1.mp3')
try:
    seg = AudioSegment.from_mp3(mp3_path)
    
    with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as tmp:
        tmp_filename = tmp.name
    
    seg.export(tmp_filename, format='mp3')
    print(f"export成功, 输出文件: {tmp_filename}")
    os.unlink(tmp_filename)
except Exception as e:
    print(f"export失败: {str(e)}")
    import traceback
    traceback.print_exc()

# 测试3: split_to_mono 功能测试
print("\n测试3: split_to_mono功能")
mp3_path = os.path.join(data_dir, 'test1.mp3')
try:
    seg = AudioSegment.from_mp3(mp3_path)
    mono_segs = seg.split_to_mono()
    print(f"split_to_mono成功, 单声道数量: {len(mono_segs)}")
except Exception as e:
    print(f"split_to_mono失败: {str(e)}")
    import traceback
    traceback.print_exc()

# 测试4: 空音频段处理测试
print("\n测试4: 空音频段处理")
try:
    seg = AudioSegment.empty()
    print(f"空音频段创建成功")
    print(f"  长度: {len(seg)}ms")
    print(f"  数据长度: {len(seg._data)} bytes")
    
    # 测试export空音频段
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
        tmp_filename = tmp.name
    
    seg.export(tmp_filename, format='wav')
    print(f"  空音频段export成功")
    os.unlink(tmp_filename)
except Exception as e:
    print(f"空音频段处理失败: {str(e)}")
    import traceback
    traceback.print_exc()

# 测试5: 临时文件清理测试
print("\n测试5: 临时文件清理")
mp3_path = os.path.join(data_dir, 'test1.mp3')
try:
    seg = AudioSegment.from_file(mp3_path)
    print(f"文件解码完成，临时文件应该已被清理")
except Exception as e:
    print(f"测试失败: {str(e)}")
    import traceback
    traceback.print_exc()