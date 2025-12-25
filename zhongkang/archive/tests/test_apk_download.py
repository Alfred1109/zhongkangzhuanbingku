#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
测试APK下载和二维码功能
"""

import requests
import json
import os

# 测试配置
BASE_URL = "http://localhost:6001"
APK_DOWNLOAD_URL = f"{BASE_URL}/download/apk"
QRCODE_API_URL = f"{BASE_URL}/api/qrcode/apk"

def test_apk_download():
    """测试APK下载功能"""
    print("=== 测试APK下载功能 ===")
    
    try:
        response = requests.get(APK_DOWNLOAD_URL)
        print(f"下载请求状态码: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ APK下载接口正常工作")
            print(f"Content-Type: {response.headers.get('Content-Type')}")
            print(f"Content-Disposition: {response.headers.get('Content-Disposition')}")
            print(f"文件大小: {len(response.content)} bytes")
            
            # 检查是否是APK文件类型
            content_type = response.headers.get('Content-Type', '')
            if 'android' in content_type or 'apk' in content_type:
                print("✅ 文件类型正确")
            else:
                print(f"⚠️  文件类型: {content_type}")
                
        elif response.status_code == 404:
            print("❌ APK文件不存在")
            try:
                error_data = response.json()
                print(f"错误信息: {error_data.get('message')}")
            except:
                pass
        else:
            print(f"❌ 下载失败: {response.status_code}")
            print(f"响应内容: {response.text[:200]}")
            
    except Exception as e:
        print(f"❌ 测试APK下载时出错: {e}")

def test_qrcode_generation():
    """测试二维码生成功能"""
    print("\n=== 测试二维码生成功能 ===")
    
    try:
        response = requests.get(QRCODE_API_URL)
        print(f"二维码生成状态码: {response.status_code}")
        
        if response.status_code == 200:
            try:
                qr_data = response.json()
                if qr_data.get('success'):
                    print("✅ 二维码生成成功")
                    print(f"下载链接: {qr_data.get('download_url')}")
                    
                    # 检查二维码数据
                    qrcode_data = qr_data.get('qrcode', '')
                    if qrcode_data.startswith('data:image/png;base64,'):
                        print("✅ 二维码图片格式正确")
                        print(f"二维码数据长度: {len(qrcode_data)} 字符")
                    else:
                        print("❌ 二维码图片格式错误")
                        
                else:
                    print(f"❌ 二维码生成失败: {qr_data.get('message')}")
                    
            except json.JSONDecodeError:
                print("❌ 二维码响应解析失败")
                print(f"响应内容: {response.text[:200]}")
                
        else:
            print(f"❌ 二维码生成请求失败: {response.status_code}")
            print(f"响应内容: {response.text[:200]}")
            
    except Exception as e:
        print(f"❌ 测试二维码生成时出错: {e}")

def test_login_page():
    """测试登录页面是否正常显示"""
    print("\n=== 测试登录页面 ===")
    
    try:
        response = requests.get(BASE_URL)
        print(f"登录页面状态码: {response.status_code}")
        
        if response.status_code == 200:
            page_content = response.text
            
            # 检查是否包含APK下载相关元素
            checks = [
                ('APK下载链接', 'APK下载' in page_content),
                ('二维码链接', '二维码' in page_content),
                ('下载图标', 'bi-download' in page_content),
                ('二维码图标', 'bi-qr-code' in page_content),
                ('二维码模态框', 'qrCodeModal' in page_content),
                ('JavaScript功能', 'showQrCode' in page_content)
            ]
            
            print("页面元素检查:")
            for check_name, check_result in checks:
                status = "✅" if check_result else "❌"
                print(f"  {status} {check_name}")
                
            all_passed = all(check[1] for check in checks)
            if all_passed:
                print("✅ 登录页面所有功能元素都已正确添加")
            else:
                print("❌ 部分功能元素缺失")
                
        else:
            print(f"❌ 登录页面访问失败: {response.status_code}")
            
    except Exception as e:
        print(f"❌ 测试登录页面时出错: {e}")

def check_apk_file():
    """检查APK文件是否存在"""
    print("\n=== 检查APK文件 ===")
    
    apk_path = "uploads/test.apk"
    
    if os.path.exists(apk_path):
        file_size = os.path.getsize(apk_path)
        print(f"✅ APK文件存在: {apk_path}")
        print(f"文件大小: {file_size} bytes")
        
        if file_size == 0:
            print("⚠️  APK文件为空，建议上传真实的APK文件")
        else:
            print("✅ APK文件有内容")
    else:
        print(f"❌ APK文件不存在: {apk_path}")
        print("建议创建或上传APK文件到uploads目录")

def generate_usage_guide():
    """生成使用指南"""
    print("\n" + "="*60)
    print("📱 APK下载功能使用指南")
    print("="*60)
    
    print("\n🔗 功能入口:")
    print(f"   登录页面: {BASE_URL}")
    print("   在版本号旁边可以看到:")
    print("   - 📥 APK下载: 直接下载APK文件")
    print("   - 📱 二维码: 显示下载二维码")
    
    print("\n📲 使用方式:")
    print("   方式1: 直接下载")
    print("   - 点击'APK下载'链接")
    print("   - 浏览器会自动下载APK文件")
    
    print("\n   方式2: 二维码下载")
    print("   - 点击'二维码'链接")
    print("   - 弹出二维码模态框")
    print("   - 用手机扫描二维码下载")
    
    print("\n🔧 API接口:")
    print(f"   下载接口: GET {APK_DOWNLOAD_URL}")
    print(f"   二维码接口: GET {QRCODE_API_URL}")
    
    print("\n📁 文件位置:")
    print("   APK文件路径: uploads/test.apk")
    print("   下载文件名: 医学数据平台.apk")
    
    print("\n✨ 特性:")
    print("   ✅ 自动生成二维码")
    print("   ✅ 响应式设计")
    print("   ✅ 错误处理")
    print("   ✅ 加载状态显示")

def main():
    """主测试函数"""
    print("🧪 开始测试APK下载和二维码功能...")
    
    # 检查APK文件
    check_apk_file()
    
    # 测试APK下载
    test_apk_download()
    
    # 测试二维码生成
    test_qrcode_generation()
    
    # 测试登录页面
    test_login_page()
    
    # 生成使用指南
    generate_usage_guide()
    
    print("\n🎉 测试完成!")
    print(f"请访问 {BASE_URL} 查看登录页面的APK下载功能")

if __name__ == "__main__":
    main()
