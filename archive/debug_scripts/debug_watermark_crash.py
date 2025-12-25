#!/usr/bin/env python3
"""
水印崩溃调试脚本
逐步测试每个可能导致C++异常的组件，找出真正的崩溃原因
"""

import numpy as np
import cv2
import os
import traceback
from PIL import Image
import sys

def test_opencv_operations():
    """测试OpenCV相关操作"""
    print("=== 测试OpenCV操作 ===")
    try:
        # 创建测试图像
        test_img = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        print(f"✓ 创建测试图像: {test_img.shape}")
        
        # 测试颜色空间转换
        gray = cv2.cvtColor(test_img, cv2.COLOR_BGR2GRAY)
        print(f"✓ BGR转灰度: {gray.shape}")
        
        # 测试数据类型转换
        gray_float = gray.astype(np.float64)
        print(f"✓ 转换为float64: {gray_float.dtype}")
        
        return gray_float
        
    except Exception as e:
        print(f"✗ OpenCV操作失败: {e}")
        traceback.print_exc()
        return None

def test_scipy_dct():
    """测试SciPy DCT操作"""
    print("\n=== 测试SciPy DCT操作 ===")
    try:
        from scipy.fftpack import dct, idct
        
        # 创建8x8测试块
        test_block = np.random.rand(8, 8).astype(np.float64)
        print(f"✓ 创建8x8测试块: {test_block.shape}")
        
        # 测试一维DCT
        dct_1d = dct(test_block[0], norm='ortho')
        print(f"✓ 一维DCT: {dct_1d.shape}")
        
        # 测试二维DCT (这里可能是问题所在)
        dct_2d = dct(dct(test_block.T, norm='ortho').T, norm='ortho')
        print(f"✓ 二维DCT: {dct_2d.shape}")
        
        # 测试逆DCT
        idct_2d = idct(idct(dct_2d.T, norm='ortho').T, norm='ortho')
        print(f"✓ 二维逆DCT: {idct_2d.shape}")
        
        return dct_2d
        
    except Exception as e:
        print(f"✗ SciPy DCT操作失败: {e}")
        traceback.print_exc()
        return None

def test_watermark_algorithm_step_by_step():
    """逐步测试水印算法的每个环节"""
    print("\n=== 逐步测试水印算法 ===")
    
    try:
        # 1. 创建测试图像
        print("1. 创建测试图像...")
        img_array = np.random.randint(0, 255, (128, 128, 3), dtype=np.uint8)
        
        # 2. 转换为灰度
        print("2. 转换为灰度...")
        gray = cv2.cvtColor(img_array, cv2.COLOR_BGR2GRAY)
        gray = gray.astype(np.float64)
        
        # 3. 分块处理
        print("3. 分块处理...")
        block_size = 8
        h, w = gray.shape
        blocks_h = h // block_size
        blocks_w = w // block_size
        print(f"   图像大小: {h}x{w}, 块数: {blocks_h}x{blocks_w}")
        
        # 4. 测试单个块的DCT
        print("4. 测试单个块的DCT...")
        block = gray[0:block_size, 0:block_size]
        print(f"   块大小: {block.shape}")
        
        from scipy.fftpack import dct
        
        # 这里是最可能崩溃的地方 - 二维DCT
        print("5. 执行二维DCT...")
        try:
            # 方法1: 先对行进行DCT，再对列进行DCT
            print("   尝试方法1: 行-列DCT...")
            dct_block_method1 = dct(dct(block, axis=1, norm='ortho'), axis=0, norm='ortho')
            print(f"   ✓ 方法1成功: {dct_block_method1.shape}")
        except Exception as e1:
            print(f"   ✗ 方法1失败: {e1}")
            
        try:
            # 方法2: 转置方法 (原代码使用的方法)
            print("   尝试方法2: 转置DCT...")
            dct_block_method2 = dct(dct(block.T, norm='ortho').T, norm='ortho')
            print(f"   ✓ 方法2成功: {dct_block_method2.shape}")
        except Exception as e2:
            print(f"   ✗ 方法2失败: {e2}")
            raise e2
            
        # 6. 测试多个块的处理
        print("6. 测试多个块的处理...")
        for i in range(min(3, blocks_h)):
            for j in range(min(3, blocks_w)):
                block = gray[i*block_size:(i+1)*block_size, j*block_size:(j+1)*block_size]
                dct_block = dct(dct(block.T, norm='ortho').T, norm='ortho')
                print(f"   块[{i},{j}] DCT成功")
        
        print("✓ 水印算法测试完成")
        return True
        
    except Exception as e:
        print(f"✗ 水印算法测试失败: {e}")
        traceback.print_exc()
        return False

def test_memory_intensive_operations():
    """测试内存密集操作"""
    print("\n=== 测试内存密集操作 ===")
    try:
        # 创建大图像测试内存处理
        print("1. 创建大图像...")
        large_img = np.random.randint(0, 255, (2048, 2048, 3), dtype=np.uint8)
        print(f"   大图像大小: {large_img.shape}, 内存: {large_img.nbytes / 1024 / 1024:.1f} MB")
        
        # 转换为灰度
        print("2. 转换大图像为灰度...")
        gray_large = cv2.cvtColor(large_img, cv2.COLOR_BGR2GRAY)
        gray_large = gray_large.astype(np.float64)
        
        # 大量块的DCT处理
        print("3. 处理大量DCT块...")
        from scipy.fftpack import dct
        block_size = 8
        h, w = gray_large.shape
        blocks_h = h // block_size
        blocks_w = w // block_size
        
        processed_blocks = 0
        max_blocks = 100  # 限制处理块数，避免太久
        
        for i in range(min(10, blocks_h)):
            for j in range(min(10, blocks_w)):
                if processed_blocks >= max_blocks:
                    break
                    
                block = gray_large[i*block_size:(i+1)*block_size, j*block_size:(j+1)*block_size]
                dct_block = dct(dct(block.T, norm='ortho').T, norm='ortho')
                processed_blocks += 1
                
                if processed_blocks % 20 == 0:
                    print(f"   已处理 {processed_blocks} 个块...")
            
            if processed_blocks >= max_blocks:
                break
        
        print(f"✓ 成功处理 {processed_blocks} 个DCT块")
        return True
        
    except Exception as e:
        print(f"✗ 内存密集操作失败: {e}")
        traceback.print_exc()
        return False

def test_actual_watermark_image():
    """测试实际的图像文件"""
    print("\n=== 测试实际图像文件 ===")
    try:
        # 创建一个实际的图像文件
        test_image_path = "crash_test_image.jpg"
        
        # 创建测试图像
        img_array = np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8)
        img = Image.fromarray(img_array)
        img.save(test_image_path, 'JPEG')
        print(f"✓ 创建测试图像: {test_image_path}")
        
        # 使用OpenCV读取
        cv_img = cv2.imread(test_image_path)
        print(f"✓ OpenCV读取图像: {cv_img.shape}")
        
        # 模拟完整的水印提取流程
        print("开始模拟完整水印提取流程...")
        
        # 转换为灰度
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        gray = gray.astype(np.float64)
        
        # DCT处理
        from scipy.fftpack import dct
        block_size = 8
        h, w = gray.shape
        blocks_h = h // block_size
        blocks_w = w // block_size
        
        extracted_bits = []
        for i in range(blocks_h):
            for j in range(blocks_w):
                # 提取8x8块
                block = gray[i*block_size:(i+1)*block_size, j*block_size:(j+1)*block_size]
                
                # DCT变换 - 这里最容易崩溃
                dct_block = dct(dct(block.T, norm='ortho').T, norm='ortho')
                
                # 提取比特
                if dct_block[1, 1] > 0:
                    extracted_bits.append(1)
                else:
                    extracted_bits.append(0)
        
        print(f"✓ 成功提取 {len(extracted_bits)} 个比特")
        
        # 清理
        if os.path.exists(test_image_path):
            os.remove(test_image_path)
            
        return True
        
    except Exception as e:
        print(f"✗ 实际图像测试失败: {e}")
        traceback.print_exc()
        return False

def main():
    """主测试函数"""
    print("开始水印崩溃调试...")
    print(f"Python版本: {sys.version}")
    print(f"NumPy版本: {np.__version__}")
    print(f"OpenCV版本: {cv2.__version__}")
    
    try:
        import scipy
        print(f"SciPy版本: {scipy.__version__}")
    except:
        print("SciPy版本: 无法获取")
    
    print("=" * 50)
    
    # 逐步测试每个组件
    tests = [
        ("OpenCV操作", test_opencv_operations),
        ("SciPy DCT", test_scipy_dct),
        ("水印算法逐步测试", test_watermark_algorithm_step_by_step),
        ("内存密集操作", test_memory_intensive_operations),
        ("实际图像测试", test_actual_watermark_image),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n开始测试: {test_name}")
        try:
            result = test_func()
            results[test_name] = "成功" if result else "失败"
        except Exception as e:
            results[test_name] = f"异常: {str(e)}"
            print(f"测试 {test_name} 发生异常: {e}")
            traceback.print_exc()
    
    # 输出总结
    print("\n" + "=" * 50)
    print("测试结果总结:")
    for test_name, result in results.items():
        status = "✓" if result == "成功" else "✗"
        print(f"{status} {test_name}: {result}")
    
    print("\n如果所有测试都通过，说明问题可能在:")
    print("1. 特定的图像数据或文件格式")
    print("2. 多线程或并发问题")
    print("3. 特定的数值条件触发的边界情况")
    print("4. 内存碎片或资源泄漏")

if __name__ == "__main__":
    main() 