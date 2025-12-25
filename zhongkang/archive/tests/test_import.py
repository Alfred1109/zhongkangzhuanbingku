#!/usr/bin/env python3
import sys
import os

print("当前工作目录:", os.getcwd())
print("Python路径:", sys.path[:3])

try:
    print("尝试导入datasources...")
    import datasources
    print("✅ datasources导入成功!")
except Exception as e:
    print("❌ 导入失败:", str(e))
    import traceback
    traceback.print_exc()
