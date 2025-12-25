#!/usr/bin/env python3
"""
重现水印崩溃的脚本
使用实际的数据和参数来复现问题
"""

import os
import sys
import tempfile
from PIL import Image
import numpy as np

def create_test_watermarked_image():
    """创建一个测试用的水印图像"""
    # 创建一个随机图像
    img_array = np.random.randint(0, 255, (512, 512, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)
    
    # 保存为临时文件
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
        img.save(f.name, 'JPEG')
        return f.name

def test_watermark_extraction_direct():
    """直接调用水印提取代码，重现崩溃"""
    print("=== 直接测试水印提取 ===")
    
    # 创建测试图像
    test_image_path = create_test_watermarked_image()
    print(f"创建测试图像: {test_image_path}")
    
    try:
        # 导入水印引擎
        from watermark.watermark.core.watermark_engine import WatermarkEngine
        
        # 使用与崩溃时相同的配置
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
        
        print(f"使用配置: {config}")
        
        # 创建水印引擎 - 这里可能崩溃
        print("创建水印引擎...")
        engine = WatermarkEngine(config)
        
        # 提取水印 - 这里最可能崩溃  
        print("开始提取水印...")
        extracted_data = engine.extract_watermark(
            input_path=test_image_path,
            password=None
        )
        
        print(f"提取结果: {extracted_data}")
        
    except Exception as e:
        print(f"异常: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # 清理
        if os.path.exists(test_image_path):
            os.remove(test_image_path)

def test_with_actual_image_processor():
    """使用实际的图像处理器测试"""
    print("\n=== 测试图像处理器 ===")
    
    test_image_path = create_test_watermarked_image()
    
    try:
        from watermark.watermark.processors.image_processor import ImageProcessor
        
        # 创建图像处理器
        processor = ImageProcessor()
        
        config = {
            'watermark': {
                'algorithm': 'DCT',
                'strength': 1.0,
                'block_size': 8
            }
        }
        
        print("开始处理图像...")
        result = processor.extract(test_image_path, config)
        print(f"处理结果: {result}")
        
    except Exception as e:
        print(f"图像处理器异常: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if os.path.exists(test_image_path):
            os.remove(test_image_path)

def test_dct_algorithm_directly():
    """直接测试DCT算法"""
    print("\n=== 直接测试DCT算法 ===")
    
    test_image_path = create_test_watermarked_image()
    
    try:
        from watermark.watermark.algorithms.dct_watermark import DCTWatermark
        import cv2
        
        # 读取图像
        image = cv2.imread(test_image_path)
        print(f"图像形状: {image.shape}")
        
        # 创建DCT水印算法
        dct_alg = DCTWatermark(block_size=8, alpha=1.0)
        
        # 尝试提取水印 - 最可能崩溃的地方
        print("开始DCT水印提取...")
        extracted_bits = dct_alg.extract_watermark(image, watermark_length=128)
        print(f"提取的比特数: {len(extracted_bits)}")
        
    except Exception as e:
        print(f"DCT算法异常: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if os.path.exists(test_image_path):
            os.remove(test_image_path)

def test_with_flask_context():
    """在Flask上下文中测试，模拟实际环境"""
    print("\n=== 在Flask上下文中测试 ===")
    
    # 设置Flask环境变量
    os.environ['FLASK_ENV'] = 'development'
    
    try:
        # 导入Flask应用
        sys.path.insert(0, '.')
        from app import app
        
        with app.app_context():
            print("在Flask上下文中...")
            test_watermark_extraction_direct()
            
    except Exception as e:
        print(f"Flask上下文测试异常: {e}")
        import traceback
        traceback.print_exc()

def test_with_threading():
    """测试多线程环境下的水印提取"""
    print("\n=== 多线程环境测试 ===")
    
    import threading
    import time
    
    def worker_thread(thread_id):
        """工作线程函数"""
        try:
            print(f"线程 {thread_id} 开始...")
            test_image_path = create_test_watermarked_image()
            
            from watermark.watermark.core.watermark_engine import WatermarkEngine
            
            config = {
                'watermark': {
                    'algorithm': 'DCT',
                    'strength': 1.0,
                    'block_size': 8
                }
            }
            
            engine = WatermarkEngine(config)
            extracted_data = engine.extract_watermark(input_path=test_image_path)
            
            print(f"线程 {thread_id} 完成: {extracted_data}")
            
            if os.path.exists(test_image_path):
                os.remove(test_image_path)
                
        except Exception as e:
            print(f"线程 {thread_id} 异常: {e}")
    
    # 创建多个线程同时进行水印提取
    threads = []
    for i in range(3):
        t = threading.Thread(target=worker_thread, args=(i,))
        threads.append(t)
        t.start()
        time.sleep(0.1)  # 稍微错开启动时间
    
    # 等待所有线程完成
    for t in threads:
        t.join()
    
    print("多线程测试完成")

def main():
    """主测试函数"""
    print("开始重现水印崩溃...")
    
    # 按照可能性从高到低的顺序测试
    tests = [
        ("直接水印提取", test_watermark_extraction_direct),
        ("图像处理器", test_with_actual_image_processor), 
        ("DCT算法", test_dct_algorithm_directly),
        ("Flask上下文", test_with_flask_context),
        ("多线程环境", test_with_threading),
    ]
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            test_func()
            print(f"✓ {test_name} 测试完成")
        except Exception as e:
            print(f"✗ {test_name} 测试失败: {e}")
            # 如果是严重错误（如段错误），打印并继续下一个测试
            import traceback
            traceback.print_exc()
        
        print()

if __name__ == "__main__":
    main() 