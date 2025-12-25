#!/usr/bin/env python3
"""
测试具体的文件上传和处理流程，模拟Web环境中的崩溃
"""

import os
import sys
import time
import tempfile
from werkzeug.utils import secure_filename
from PIL import Image
import numpy as np

def create_test_upload_file():
    """创建一个模拟用户上传的文件"""
    # 创建测试图像
    img_array = np.random.randint(0, 255, (400, 400, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)
    
    # 创建临时文件模拟用户上传
    temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
    img.save(temp_file.name, 'JPEG')
    temp_file.close()
    
    return temp_file.name

def test_file_processing_as_web():
    """模拟Web环境中的文件处理流程"""
    print("=== 模拟Web文件处理流程 ===")
    
    # 1. 模拟用户上传文件
    upload_file_path = create_test_upload_file()
    print(f"创建上传文件: {upload_file_path}")
    
    try:
        # 2. 模拟Web框架的文件处理 - 这可能是问题所在
        print("模拟Web文件处理...")
        
        # 获取原始文件名（模拟request.files['file'].filename）
        original_filename = "测试图像.jpg"  # 含中文文件名
        
        # 3. 创建临时目录（模拟应用的temp目录）
        temp_dir = os.path.join(os.getcwd(), 'temp')
        os.makedirs(temp_dir, exist_ok=True)
        print(f"创建临时目录: {temp_dir}")
        
        # 4. 处理文件名（模拟secure_filename处理）
        temp_filename = secure_filename(original_filename)
        print(f"安全文件名: {temp_filename}")
        
        # 5. 生成临时文件路径（与水印验证代码相同的逻辑）
        temp_path = os.path.join(temp_dir, f"verify_{int(time.time())}_{temp_filename}")
        print(f"临时文件路径: {temp_path}")
        
        # 6. 复制文件到临时路径（模拟file.save()）
        print("保存文件到临时路径...")
        with open(upload_file_path, 'rb') as src:
            with open(temp_path, 'wb') as dst:
                dst.write(src.read())
        
        print(f"文件保存成功，大小: {os.path.getsize(temp_path)} 字节")
        
        # 7. 现在调用水印验证（这里可能崩溃）
        print("开始水印验证...")
        test_watermark_with_temp_file(temp_path)
        
    except Exception as e:
        print(f"文件处理异常: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # 清理文件
        for file_path in [upload_file_path, temp_path]:
            if 'file_path' in locals() and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except:
                    pass

def test_watermark_with_temp_file(temp_path):
    """使用临时文件进行水印验证"""
    try:
        # 完全按照datasources.py中的逻辑进行
        from watermark.watermark.core.watermark_engine import WatermarkEngine
        
        # 使用相同的配置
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
        
        print(f"创建水印引擎，配置: {config}")
        
        # 创建引擎
        engine = WatermarkEngine(config)
        
        # 提取水印 - 使用与Web代码相同的参数
        print("开始提取水印...")
        extracted_data = engine.extract_watermark(
            input_path=temp_path,
            password=None
        )
        
        print(f"提取成功: {extracted_data}")
        return True
        
    except Exception as e:
        print(f"水印验证失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_file_path_issues():
    """测试文件路径相关的问题"""
    print("\n=== 测试文件路径问题 ===")
    
    # 测试不同的文件路径情况
    test_paths = [
        "正常路径.jpg",
        "包含 空格 的路径.jpg", 
        "包含中文字符的路径.jpg",
        "very_long_filename_that_might_cause_issues_in_some_systems.jpg",
        "../../../etc/passwd",  # 路径穿越测试
        "file with unicode 🚀.jpg",
    ]
    
    for original_name in test_paths:
        try:
            print(f"\n测试文件名: {original_name}")
            
            # 应用secure_filename
            safe_name = secure_filename(original_name)
            print(f"安全文件名: {safe_name}")
            
            # 生成临时路径
            temp_dir = os.path.join(os.getcwd(), 'temp')
            temp_path = os.path.join(temp_dir, f"verify_{int(time.time())}_{safe_name}")
            print(f"生成路径: {temp_path}")
            
            # 检查路径长度
            if len(temp_path) > 255:
                print("⚠️ 路径过长，可能导致问题")
            
            time.sleep(0.01)  # 避免时间戳重复
            
        except Exception as e:
            print(f"路径处理异常: {e}")

def test_concurrent_file_access():
    """测试并发文件访问"""
    print("\n=== 测试并发文件访问 ===")
    
    import threading
    import time
    
    # 创建共享的测试文件
    shared_file = create_test_upload_file()
    print(f"创建共享文件: {shared_file}")
    
    def worker_access_file(worker_id):
        """工作线程访问文件"""
        try:
            print(f"工作线程 {worker_id} 开始...")
            
            # 每个线程尝试处理同一个文件
            temp_dir = os.path.join(os.getcwd(), 'temp')
            temp_path = os.path.join(temp_dir, f"verify_{worker_id}_{int(time.time())}_test.jpg")
            
            # 复制文件
            with open(shared_file, 'rb') as src:
                with open(temp_path, 'wb') as dst:
                    dst.write(src.read())
            
            # 进行水印验证
            success = test_watermark_with_temp_file(temp_path)
            print(f"工作线程 {worker_id} {'成功' if success else '失败'}")
            
            # 清理
            if os.path.exists(temp_path):
                os.remove(temp_path)
                
        except Exception as e:
            print(f"工作线程 {worker_id} 异常: {e}")
    
    # 启动多个线程
    threads = []
    for i in range(5):
        t = threading.Thread(target=worker_access_file, args=(i,))
        threads.append(t)
        t.start()
        time.sleep(0.1)  # 稍微错开
    
    # 等待完成
    for t in threads:
        t.join()
    
    # 清理
    if os.path.exists(shared_file):
        os.remove(shared_file)
    
    print("并发访问测试完成")

def main():
    """主测试函数"""
    print("开始测试具体的文件处理流程...")
    
    tests = [
        ("Web文件处理流程", test_file_processing_as_web),
        ("文件路径问题", test_file_path_issues),
        ("并发文件访问", test_concurrent_file_access),
    ]
    
    for test_name, test_func in tests:
        print(f"\n{'='*30} {test_name} {'='*30}")
        try:
            test_func()
            print(f"✓ {test_name} 完成")
        except Exception as e:
            print(f"✗ {test_name} 失败: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    main() 