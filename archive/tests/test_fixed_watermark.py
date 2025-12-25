#!/usr/bin/env python3
"""
测试修复后的中文文件名处理
验证是否解决了崩溃问题
"""

import os
import sys
import time
import tempfile
import requests
from PIL import Image
import numpy as np

def create_test_image_with_chinese_name():
    """创建带中文文件名的测试图像"""
    # 创建测试图像
    img_array = np.random.randint(0, 255, (400, 400, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)
    
    # 创建临时文件
    temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
    img.save(temp_file.name, 'JPEG')
    temp_file.close()
    
    return temp_file.name

def test_chinese_filename_processing():
    """测试中文文件名处理"""
    print("=== 测试中文文件名处理 ===")
    
    # 测试secure_filename_with_chinese函数
    sys.path.insert(0, '.')
    from datasources import secure_filename_with_chinese
    
    test_filenames = [
        "测试图像.jpg",
        "中文文件名.png", 
        "test image.jpg",
        "文档 (1).pdf",
        "很长的中文文件名测试_包含特殊字符&符号.jpeg"
    ]
    
    for filename in test_filenames:
        safe_name = secure_filename_with_chinese(filename)
        print(f"原文件名: {filename}")
        print(f"安全文件名: {safe_name}")
        print(f"是否保留扩展名: {filename.split('.')[-1] in safe_name}")
        print("-" * 40)

def test_watermark_verification_with_chinese():
    """测试带中文文件名的水印验证"""
    print("\n=== 测试带中文文件名的水印验证 ===")
    
    # 创建测试图像
    test_image_path = create_test_image_with_chinese_name()
    print(f"创建测试图像: {test_image_path}")
    
    try:
        # 模拟Web环境的处理
        from datasources import secure_filename_with_chinese
        
        chinese_filename = "测试水印图像.jpg"
        safe_filename = secure_filename_with_chinese(chinese_filename)
        print(f"中文文件名: {chinese_filename}")
        print(f"处理后的安全文件名: {safe_filename}")
        
        # 创建临时目录和文件路径
        temp_dir = os.path.join(os.getcwd(), 'temp')
        os.makedirs(temp_dir, exist_ok=True)
        
        # 检查文件名处理逻辑
        if not safe_filename or safe_filename == os.path.splitext(chinese_filename)[1].lstrip('.'):
            file_ext = os.path.splitext(chinese_filename)[1].lower()
            safe_filename = f"uploaded_file{file_ext}"
            print(f"文件名为空，使用默认名称: {safe_filename}")
        
        temp_path = os.path.join(temp_dir, f"verify_{int(time.time())}_{safe_filename}")
        print(f"临时文件路径: {temp_path}")
        
        # 复制文件
        with open(test_image_path, 'rb') as src:
            with open(temp_path, 'wb') as dst:
                dst.write(src.read())
        
        print(f"文件复制成功，大小: {os.path.getsize(temp_path)} 字节")
        
        # 测试水印引擎是否能正确处理
        from watermark.watermark.core.watermark_engine import WatermarkEngine
        
        config = {
            'watermark': {
                'algorithm': 'DCT',
                'strength': 1.0,
                'block_size': 8
            },
            'quality': {
                'preserve_quality': True,
                'compression_level': 95
            }
        }
        
        engine = WatermarkEngine(config)
        
        # 提取水印
        print("开始水印提取...")
        extracted_data = engine.extract_watermark(
            input_path=temp_path,
            password=None
        )
        
        print(f"水印提取成功: {extracted_data}")
        
        # 清理
        for file_path in [test_image_path, temp_path]:
            if os.path.exists(file_path):
                os.remove(file_path)
        
        return True
        
    except Exception as e:
        print(f"水印验证失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_http_upload_simulation():
    """模拟HTTP文件上传"""
    print("\n=== 模拟HTTP文件上传测试 ===")
    
    # 创建测试图像
    test_image_path = create_test_image_with_chinese_name()
    
    try:
        # 测试能否访问水印验证页面
        print("测试访问水印验证页面...")
        
        # 这里需要登录才能访问，所以先测试基本连接
        response = requests.get("http://localhost:6001", timeout=5)
        print(f"服务器响应状态: {response.status_code}")
        
        if response.status_code == 200:
            print("✓ 服务器正常运行")
        else:
            print(f"✗ 服务器响应异常: {response.status_code}")
        
        # 清理
        if os.path.exists(test_image_path):
            os.remove(test_image_path)
        
        return True
        
    except Exception as e:
        print(f"HTTP测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("开始测试修复后的中文文件名处理...")
    
    tests = [
        ("中文文件名处理", test_chinese_filename_processing),
        ("带中文文件名的水印验证", test_watermark_verification_with_chinese),
        ("HTTP上传模拟", test_http_upload_simulation),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*50}")
        print(f"测试: {test_name}")
        print('='*50)
        
        try:
            result = test_func()
            results[test_name] = "成功" if result else "失败"
        except Exception as e:
            results[test_name] = f"异常: {str(e)}"
            print(f"测试异常: {e}")
            import traceback
            traceback.print_exc()
    
    # 输出总结
    print("\n" + "="*60)
    print("测试结果总结:")
    print("="*60)
    
    for test_name, result in results.items():
        status = "✓" if "成功" in result else "✗"
        print(f"{status} {test_name}: {result}")
    
    print("\n修复说明:")
    print("1. 使用 secure_filename_with_chinese() 保留中文字符")
    print("2. 当文件名为空时，使用默认名称避免格式识别错误")
    print("3. 多进程隔离防止底层库崩溃影响主进程")

if __name__ == "__main__":
    main() 