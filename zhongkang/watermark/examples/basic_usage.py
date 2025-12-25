#!/usr/bin/env python3
"""
数字水印系统基本使用示例

这个示例展示了如何使用水印系统的基本功能：
1. 创建测试图像
2. 嵌入水印
3. 提取水印
4. 验证结果
"""
import sys
import os
import numpy as np
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from watermark import WatermarkEngine

def create_test_image():
    """创建一个简单的测试图像"""
    try:
        import cv2
        
        # 创建 512x512 的测试图像
        image = np.random.randint(0, 256, (512, 512, 3), dtype=np.uint8)
        
        # 添加一些结构化内容
        cv2.rectangle(image, (100, 100), (400, 400), (255, 255, 255), -1)
        cv2.rectangle(image, (150, 150), (350, 350), (128, 128, 128), -1)
        cv2.putText(image, "TEST IMAGE", (180, 260), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
        
        # 保存测试图像
        cv2.imwrite("test_image.jpg", image)
        print("✅ 测试图像创建成功: test_image.jpg")
        return True
        
    except ImportError:
        print("⚠️ OpenCV未安装，创建简单的测试图像")
        # 创建简单的RGB图像
        image = np.random.randint(0, 256, (512, 512, 3), dtype=np.uint8)
        
        try:
            from PIL import Image
            pil_image = Image.fromarray(image)
            pil_image.save("test_image.jpg")
            print("✅ 测试图像创建成功: test_image.jpg")
            return True
        except ImportError:
            print("❌ 需要安装 Pillow 库来创建测试图像")
            return False

def main():
    """主演示函数"""
    print("🎯 数字水印系统基本使用演示")
    print("=" * 50)
    
    # 1. 创建测试图像
    print("\n📸 步骤1：创建测试图像")
    if not create_test_image():
        print("❌ 无法创建测试图像，程序退出")
        return
    
    # 2. 配置水印引擎
    print("\n⚙️ 步骤2：配置水印引擎")
    config = {
        'watermark': {
            'algorithm': 'DCT',
            'strength': 0.15,  # 稍微提高强度以便于检测
            'block_size': 8
        },
        'quality': {
            'compression_level': 90
        }
    }
    
    engine = WatermarkEngine(config)
    print("✅ 水印引擎初始化完成")
    
    # 3. 嵌入水印
    print("\n💧 步骤3：嵌入水印")
    watermark_text = "版权所有 © 2024 数字水印系统"
    password = "demo123456"
    
    try:
        success = engine.embed_watermark(
            input_path="test_image.jpg",
            output_path="watermarked_image.jpg",
            watermark_data=watermark_text,
            password=password
        )
        
        if success:
            print(f"✅ 水印嵌入成功！")
            print(f"   原始图像: test_image.jpg")
            print(f"   水印图像: watermarked_image.jpg")
            print(f"   水印内容: {watermark_text}")
        else:
            print("❌ 水印嵌入失败")
            return
            
    except Exception as e:
        print(f"❌ 水印嵌入过程出错: {str(e)}")
        return
    
    # 4. 提取水印
    print("\n🔍 步骤4：提取水印")
    try:
        extracted_watermark = engine.extract_watermark(
            input_path="watermarked_image.jpg",
            password=password
        )
        
        if extracted_watermark:
            if isinstance(extracted_watermark, bytes):
                try:
                    decoded_text = extracted_watermark.decode('utf-8').rstrip('\x00')
                    print(f"✅ 水印提取成功！")
                    print(f"   提取内容: {decoded_text}")
                    
                    # 验证水印是否匹配
                    if watermark_text in decoded_text:
                        print("🎉 水印验证成功！内容完全匹配")
                    else:
                        print("⚠️ 水印内容部分匹配或有轻微差异")
                        
                except UnicodeDecodeError:
                    print(f"✅ 水印提取成功（二进制数据）: {len(extracted_watermark)} 字节")
            else:
                print(f"✅ 水印提取成功: {extracted_watermark}")
        else:
            print("❌ 水印提取失败或密码错误")
            
    except Exception as e:
        print(f"❌ 水印提取过程出错: {str(e)}")
    
    # 5. 错误密码测试
    print("\n🔐 步骤5：错误密码测试")
    try:
        wrong_watermark = engine.extract_watermark(
            input_path="watermarked_image.jpg",
            password="wrong_password"
        )
        
        if wrong_watermark:
            print("⚠️ 意外：使用错误密码仍然提取到了数据")
        else:
            print("✅ 安全验证成功：错误密码无法提取水印")
            
    except Exception as e:
        print(f"✅ 安全验证成功：错误密码导致异常 - {str(e)}")
    
    # 6. 获取文件信息
    print("\n📊 步骤6：获取文件信息")
    try:
        from watermark.processors.image_processor import ImageProcessor
        processor = ImageProcessor()
        
        # 原始图像信息
        original_info = processor.get_image_info("test_image.jpg")
        watermarked_info = processor.get_image_info("watermarked_image.jpg")
        
        if original_info and watermarked_info:
            print("📋 图像信息对比:")
            print(f"   原始图像: {original_info['width']}x{original_info['height']}")
            print(f"   水印图像: {watermarked_info['width']}x{watermarked_info['height']}")
            print(f"   水印容量: {watermarked_info['watermark_capacity_bytes']} 字节")
            
    except Exception as e:
        print(f"⚠️ 获取文件信息失败: {str(e)}")
    
    # 7. 清理文件
    print("\n🧹 步骤7：清理临时文件")
    cleanup_files = ["test_image.jpg", "watermarked_image.jpg"]
    
    for file in cleanup_files:
        try:
            if os.path.exists(file):
                os.remove(file)
                print(f"🗑️ 已删除: {file}")
        except Exception as e:
            print(f"⚠️ 删除文件失败 {file}: {str(e)}")
    
    print("\n🎉 演示完成！")
    print("\n💡 下一步建议:")
    print("   1. 尝试不同的水印强度设置")
    print("   2. 测试不同格式的图像文件")
    print("   3. 实验各种攻击后的水印恢复能力")
    print("   4. 查看 README.md 了解更多功能")

if __name__ == "__main__":
    main() 