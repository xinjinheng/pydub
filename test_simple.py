# 简单测试导入功能
print("测试导入pydub模块")
try:
    from pydub import AudioSegment
    print("✓ 导入pydub成功")
except Exception as e:
    print(f"✗ 导入pydub失败: {e}")

# 测试模块路径
import os
print(f"当前目录: {os.getcwd()}")
print(f"pydub路径: {os.path.dirname(os.path.abspath(__import__('pydub').__file__))}")