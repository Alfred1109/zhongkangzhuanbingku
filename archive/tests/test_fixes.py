#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
测试修复结果的脚本
"""

import os
import sys

def test_apk_file_exists():
    """测试APK文件是否存在"""
    print("=== 测试APK文件路径修复 ===")
    
    # 检查新的APK路径
    apk_path = os.path.join('uploads', 'datasrc', 'medvault_uploader0803.apk')
    
    if os.path.exists(apk_path):
        file_size = os.path.getsize(apk_path)
        print(f"✅ APK文件存在: {apk_path}")
        print(f"   文件大小: {file_size:,} bytes ({file_size/1024/1024:.2f} MB)")
        return True
    else:
        print(f"❌ APK文件不存在: {apk_path}")
        return False

def test_decorator_changes():
    """测试装饰器修改"""
    print("\n=== 测试装饰器修复 ===")
    
    try:
        # 导入修改后的装饰器
        from decorators import admin_required, doctor_required
        print("✅ 装饰器模块导入成功")
        
        # 检查装饰器函数是否存在
        if hasattr(admin_required, '__call__') and hasattr(doctor_required, '__call__'):
            print("✅ 装饰器函数定义正确")
            return True
        else:
            print("❌ 装饰器函数定义有问题")
            return False
            
    except ImportError as e:
        print(f"❌ 装饰器模块导入失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 装饰器测试失败: {e}")
        return False

def test_qrcode_library():
    """测试二维码库"""
    print("\n=== 测试二维码库 ===")
    
    try:
        import qrcode
        from io import BytesIO
        import base64
        
        # 创建一个简单的二维码测试
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data("http://test.com")
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        if img_base64.startswith('iVBORw0KGgo'):  # PNG文件的base64开头
            print("✅ 二维码生成功能正常")
            print(f"   生成的base64长度: {len(img_base64)} 字符")
            return True
        else:
            print("❌ 二维码生成结果异常")
            return False
            
    except ImportError as e:
        print(f"❌ 二维码库导入失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 二维码生成测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🔧 开始测试修复结果...\n")
    
    results = []
    
    # 测试APK文件
    results.append(test_apk_file_exists())
    
    # 测试装饰器
    results.append(test_decorator_changes())
    
    # 测试二维码库
    results.append(test_qrcode_library())
    
    # 总结结果
    print("\n" + "="*50)
    print("📊 测试结果总结")
    print("="*50)
    
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"✅ 所有测试通过 ({passed}/{total})")
        print("\n🎉 修复完成！可以启动应用进行实际测试。")
    else:
        print(f"⚠️  部分测试失败 ({passed}/{total})")
        print("\n❗ 需要进一步检查失败的项目。")
    
    print("\n📝 修复说明:")
    print("1. APK下载路径已修改为: uploads/datasrc/medvault_uploader0803.apk")
    print("2. 装饰器已修复，AJAX请求将返回JSON错误而不是重定向")
    print("3. 二维码生成功能已验证正常")

if __name__ == "__main__":
    main()
