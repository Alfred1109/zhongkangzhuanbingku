#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试逻辑核查功能
检查为什么点击后一直转圈圈不出内容
"""

import requests
import json
import time

def test_logic_check_api():
    """测试逻辑核查API"""
    
    # 配置参数 - 请根据实际情况修改
    BASE_URL = "http://localhost:6003"
    DATASET_ID = "1"  # 请替换为实际的数据集ID
    PROJECT_ID = "1"  # 请替换为实际的项目ID
    
    print("=" * 60)
    print("逻辑核查功能调试")
    print("=" * 60)
    print(f"服务器地址: {BASE_URL}")
    print(f"数据集ID: {DATASET_ID}")
    print(f"项目ID: {PROJECT_ID}")
    
    # 测试步骤1: 检查数据集信息API
    print("\n📋 步骤1: 检查数据集信息API")
    print("-" * 40)
    
    try:
        info_url = f"{BASE_URL}/api/datasets/{DATASET_ID}/info"
        print(f"请求URL: {info_url}")
        
        # 注意：这个API需要登录认证，直接调用会失败
        response = requests.get(info_url)
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ 数据集信息获取成功")
            print(f"数据集名称: {result.get('name', '未知')}")
        elif response.status_code == 401:
            print("⚠️ 需要登录认证 (预期结果)")
        else:
            print(f"❌ 请求失败: {response.text}")
    
    except Exception as e:
        print(f"❌ 请求异常: {str(e)}")
    
    # 测试步骤2: 检查逻辑核查API
    print("\n🔍 步骤2: 检查逻辑核查API")
    print("-" * 40)
    
    try:
        logic_check_url = f"{BASE_URL}/api/datasets/{DATASET_ID}/logic_check?project_id={PROJECT_ID}"
        print(f"请求URL: {logic_check_url}")
        
        start_time = time.time()
        response = requests.get(logic_check_url, timeout=30)
        end_time = time.time()
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应时间: {end_time - start_time:.2f} 秒")
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                print("✅ 逻辑核查执行成功")
                stats = result.get('stats', {})
                print(f"总记录数: {stats.get('total_records', 0)}")
                print(f"有效记录: {stats.get('valid_records', 0)}")
                print(f"无效记录: {stats.get('invalid_records', 0)}")
                print(f"错误总数: {stats.get('total_errors', 0)}")
                
                errors = result.get('errors', [])
                if errors:
                    print(f"前3个错误示例:")
                    for i, error in enumerate(errors[:3]):
                        print(f"  {i+1}. {error}")
                else:
                    print("没有发现逻辑错误")
            else:
                print(f"❌ 逻辑核查失败: {result.get('message')}")
        elif response.status_code == 401:
            print("⚠️ 需要登录认证")
        elif response.status_code == 403:
            print("⚠️ 权限不足")
        elif response.status_code == 404:
            print("⚠️ 数据集或项目不存在")
        else:
            print(f"❌ 请求失败: {response.text}")
    
    except requests.exceptions.Timeout:
        print("❌ 请求超时 - 这可能是导致转圈圈的原因！")
    except Exception as e:
        print(f"❌ 请求异常: {str(e)}")
    
    # 测试步骤3: 检查逻辑核查报告API
    print("\n📊 步骤3: 检查逻辑核查报告API")
    print("-" * 40)
    
    try:
        report_url = f"{BASE_URL}/api/datasets/{DATASET_ID}/logic_check_report?project_id={PROJECT_ID}"
        print(f"请求URL: {report_url}")
        
        start_time = time.time()
        response = requests.get(report_url, timeout=30)
        end_time = time.time()
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应时间: {end_time - start_time:.2f} 秒")
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                print("✅ 报告生成成功")
                print(f"报告HTML长度: {len(result.get('report_html', ''))}")
                print(f"包含图表数据: {'severity_data' in result}")
            else:
                print(f"❌ 报告生成失败: {result.get('message')}")
        elif response.status_code == 401:
            print("⚠️ 需要登录认证")
        else:
            print(f"❌ 请求失败: {response.text}")
    
    except requests.exceptions.Timeout:
        print("❌ 请求超时 - 这可能是导致转圈圈的原因！")
    except Exception as e:
        print(f"❌ 请求异常: {str(e)}")

def analyze_potential_issues():
    """分析可能的问题"""
    print("\n" + "=" * 60)
    print("可能导致转圈圈的问题分析")
    print("=" * 60)
    
    print("🔍 常见问题:")
    print("1. **API超时**: 逻辑核查处理大量数据时可能超时")
    print("2. **权限问题**: 用户没有访问数据集的权限")
    print("3. **数据库连接**: 数据库查询缓慢或连接问题")
    print("4. **JavaScript错误**: 前端代码异常导致无法处理响应")
    print("5. **服务器错误**: 后端处理过程中发生异常")
    
    print("\n🔧 调试建议:")
    print("1. **检查浏览器控制台**: 查看是否有JavaScript错误")
    print("2. **检查网络面板**: 查看API请求的状态和响应时间")
    print("3. **检查服务器日志**: 查看后端是否有错误日志")
    print("4. **检查数据库**: 确认数据集和项目数据是否正常")
    print("5. **检查权限**: 确认当前用户有访问权限")
    
    print("\n📋 具体检查步骤:")
    print("1. 打开浏览器开发者工具 (F12)")
    print("2. 切换到 Network (网络) 面板")
    print("3. 点击逻辑核查按钮")
    print("4. 观察网络请求:")
    print("   - 是否发送了请求?")
    print("   - 请求状态码是什么?")
    print("   - 响应时间多长?")
    print("   - 响应内容是什么?")
    print("5. 切换到 Console (控制台) 面板")
    print("6. 查看是否有错误信息")

def show_frontend_debug_code():
    """显示前端调试代码"""
    print("\n" + "=" * 60)
    print("前端调试代码")
    print("=" * 60)
    
    print("在浏览器控制台中运行以下代码来调试:")
    print()
    print("```javascript")
    print("// 1. 检查逻辑核查按钮是否存在")
    print("const logicCheckBtns = document.querySelectorAll('.logic-check-btn');")
    print("console.log('逻辑核查按钮数量:', logicCheckBtns.length);")
    print()
    print("// 2. 手动触发逻辑核查")
    print("if (logicCheckBtns.length > 0) {")
    print("    const btn = logicCheckBtns[0];")
    print("    const datasetId = btn.getAttribute('data-dataset-id');")
    print("    const projectId = btn.getAttribute('data-project-id');")
    print("    console.log('数据集ID:', datasetId, '项目ID:', projectId);")
    print("    ")
    print("    // 手动发送请求")
    print("    fetch(`/api/datasets/${datasetId}/logic_check?project_id=${projectId}`)")
    print("        .then(response => {")
    print("            console.log('响应状态:', response.status);")
    print("            return response.json();")
    print("        })")
    print("        .then(data => {")
    print("            console.log('响应数据:', data);")
    print("        })")
    print("        .catch(error => {")
    print("            console.error('请求错误:', error);")
    print("        });")
    print("}")
    print("```")
    
    print("\n📝 检查要点:")
    print("- 按钮的 data-dataset-id 和 data-project-id 属性是否正确")
    print("- 网络请求是否正常发送")
    print("- 响应状态码和内容")
    print("- 是否有JavaScript异常")

if __name__ == "__main__":
    test_logic_check_api()
    analyze_potential_issues()
    show_frontend_debug_code()
    
    print("\n🎯 总结:")
    print("逻辑核查功能转圈圈的问题可能是:")
    print("1. API请求超时或失败")
    print("2. 权限验证问题")
    print("3. 前端JavaScript错误")
    print("4. 数据处理时间过长")
    print("\n建议使用浏览器开发者工具进行详细调试！")
