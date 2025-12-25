#!/usr/bin/env python3
"""
测试数据集信息API的脚本
用于验证 /api/datasets/{id}/info 接口返回的数据结构
"""

import requests
import json
import sys

def test_dataset_info_api():
    """测试数据集信息API"""
    
    # 测试URL
    base_url = "http://localhost:6000"
    
    # 首先尝试获取数据集列表
    try:
        # 这里需要先登录，但为了简单测试，我们直接测试API结构
        print("测试数据集信息API...")
        
        # 假设有一个数据集ID为1的数据集
        dataset_id = 1
        url = f"{base_url}/api/datasets/{dataset_id}/info"
        
        print(f"请求URL: {url}")
        
        # 发送请求（注意：实际使用时需要登录和认证）
        response = requests.get(url)
        
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("响应数据结构:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            
            # 检查数据结构
            if 'success' in data and data['success']:
                if 'data' in data:
                    print("\n✓ 数据结构正确：包含 'data' 字段")
                    if 'custom_fields' in data['data']:
                        print("✓ 包含 custom_fields 字段")
                        custom_fields = data['data']['custom_fields']
                        if custom_fields:
                            print(f"✓ custom_fields 内容: {custom_fields[:100]}...")
                        else:
                            print("⚠ custom_fields 为空")
                    else:
                        print("✗ 缺少 custom_fields 字段")
                else:
                    print("✗ 数据结构错误：缺少 'data' 字段")
            else:
                print("✗ API调用失败")
        else:
            print(f"✗ HTTP请求失败: {response.status_code}")
            print(f"响应内容: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("✗ 无法连接到服务器，请确保应用程序正在运行")
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")

if __name__ == "__main__":
    test_dataset_info_api()
