#!/usr/bin/env python3
"""
水印参数匹配测试脚本
演示独立水印系统和数据源管理系统之间的参数不匹配问题
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

def test_independent_watermark_system():
    """测试独立水印系统"""
    print("=== 测试独立水印系统 ===")
    
    # 切换到watermark目录
    watermark_dir = Path('watermark')
    if not watermark_dir.exists():
        print("watermark目录不存在")
        return None
    
    os.chdir(watermark_dir)
    sys.path.insert(0, str(watermark_dir.absolute()))
    
    try:
        from watermark.core.watermark_engine import WatermarkEngine
        
        # 使用默认配置（与config.yaml一致）
        config = {
            'watermark': {
                'algorithm': 'DCT',
                'strength': 0.1,
                'block_size': 8
            },
            'quality': {
                'compression_level': 95
            }
        }
        
        print(f"独立系统配置: {config}")
        
        # 创建引擎
        engine = WatermarkEngine(config)
        
        # 检查是否有测试图片
        test_image = 'uploads/wallpaperflare.com_wallpaper.jpg'
        if os.path.exists(test_image):
            print(f"找到测试图片: {test_image}")
            
            # 添加水印
            watermark_text = "测试水印内容"
            output_path = 'uploads/test_watermark_match.jpg'
            
            success = engine.embed_watermark(
                input_path=test_image,
                output_path=output_path,
                watermark_data=watermark_text,
                password=None
            )
            
            if success:
                print(f"✅ 水印添加成功: {output_path}")
                
                # 立即验证
                extracted = engine.extract_watermark(
                    input_path=output_path,
                    password=None
                )
                
                if extracted:
                    extracted_text = extracted.decode('utf-8', errors='ignore').rstrip('\x00').strip()
                    print(f"✅ 水印验证成功: '{extracted_text}'")
                    return {
                        'config': config,
                        'watermark_text': watermark_text,
                        'file_path': output_path,
                        'extracted_text': extracted_text
                    }
                else:
                    print("❌ 水印验证失败")
            else:
                print("❌ 水印添加失败")
        else:
            print(f"测试图片不存在: {test_image}")
            
    except Exception as e:
        print(f"❌ 独立系统测试失败: {str(e)}")
    finally:
        os.chdir('..')
        
    return None

def test_datasource_watermark_system(test_file, expected_config, expected_text):
    """测试数据源管理系统的水印验证"""
    print("\n=== 测试数据源管理系统水印验证 ===")
    
    # 导入数据源系统的水印提取函数
    try:
        from datasources import safe_watermark_extraction
        
        # 测试不同的参数配置
        test_configs = [
            # 正确的配置
            {
                'name': '正确配置',
                'algorithm': expected_config['watermark']['algorithm'],
                'strength': expected_config['watermark']['strength'],
                'quality': expected_config['quality']['compression_level']
            },
            # 错误的强度
            {
                'name': '错误强度',
                'algorithm': expected_config['watermark']['algorithm'],
                'strength': 0.2,  # 不同的强度
                'quality': expected_config['quality']['compression_level']
            },
            # 错误的质量
            {
                'name': '错误质量',
                'algorithm': expected_config['watermark']['algorithm'],
                'strength': expected_config['watermark']['strength'],
                'quality': 80  # 不同的质量
            }
        ]
        
        for test_config in test_configs:
            print(f"\n--- 测试: {test_config['name']} ---")
            print(f"参数: 算法={test_config['algorithm']}, 强度={test_config['strength']}, 质量={test_config['quality']}")
            
            success, extracted_data, error_message = safe_watermark_extraction(
                temp_path=test_file,
                algorithm=test_config['algorithm'],
                strength=test_config['strength'],
                quality=test_config['quality'],
                password=None,
                timeout=30
            )
            
            if success and extracted_data:
                extracted_text = None
                if isinstance(extracted_data, bytes):
                    try:
                        extracted_text = extracted_data.decode('utf-8').rstrip('\x00').strip()
                    except UnicodeDecodeError:
                        extracted_text = f"二进制数据 ({len(extracted_data)} 字节)"
                else:
                    extracted_text = str(extracted_data).strip()
                
                print(f"✅ 提取成功: '{extracted_text}'")
                
                # 检查是否匹配预期文本
                if expected_text in extracted_text or extracted_text in expected_text:
                    print(f"✅ 内容匹配!")
                else:
                    print(f"❌ 内容不匹配! 预期: '{expected_text}', 实际: '{extracted_text}'")
            else:
                print(f"❌ 提取失败: {error_message}")
                
    except Exception as e:
        print(f"❌ 数据源系统测试失败: {str(e)}")
        import traceback
        traceback.print_exc()

def main():
    """主函数"""
    print("🔍 水印参数匹配问题诊断")
    print("=" * 50)
    
    # 测试独立水印系统
    result = test_independent_watermark_system()
    
    if result:
        # 测试数据源管理系统
        test_datasource_watermark_system(
            test_file=result['file_path'],
            expected_config=result['config'],
            expected_text=result['watermark_text']
        )
        
        print("\n" + "=" * 50)
        print("🎯 诊断结论:")
        print("1. 独立水印系统使用配置:", result['config'])
        print("2. 数据源管理系统需要使用相同的参数才能正确验证")
        print("3. 如果参数不匹配，验证就会失败")
        print("\n💡 解决方案:")
        print("1. 确保数据源的水印配置与添加水印时使用的参数一致")
        print("2. 或者在验证时使用与添加时相同的默认参数")
    else:
        print("\n❌ 无法完成测试，独立水印系统测试失败")

if __name__ == '__main__':
    main() 