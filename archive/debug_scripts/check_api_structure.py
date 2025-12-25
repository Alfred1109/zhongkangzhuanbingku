#!/usr/bin/env python3
"""
直接检查API返回的数据结构
"""

from app import app, db, DataSet
import json

def check_api_structure():
    """检查API返回的数据结构"""
    
    with app.app_context():
        # 获取第一个数据集
        dataset = DataSet.query.first()
        if not dataset:
            print("没有找到数据集")
            return
            
        print(f"检查数据集: {dataset.name} (ID: {dataset.id})")
        
        # 模拟API返回的数据结构
        custom_fields = []
        if dataset.custom_fields:
            try:
                custom_fields = json.loads(dataset.custom_fields)
                field_count = len(custom_fields) if custom_fields else 0
            except (json.JSONDecodeError, Exception):
                field_count = 0
        
        # 这是当前API返回的数据结构
        api_response = {
            'success': True,
            'data': {
                'id': dataset.id,
                'name': dataset.name,
                'description': dataset.description,
                'custom_fields': dataset.custom_fields,  # 这是JSON字符串
                'field_count': field_count,
                # ... 其他字段
            }
        }
        
        print("\n当前API返回的数据结构:")
        print(f"data.data.custom_fields 类型: {type(api_response['data']['custom_fields'])}")
        print(f"data.data.custom_fields 长度: {len(api_response['data']['custom_fields']) if api_response['data']['custom_fields'] else 0}")
        
        # 测试前端代码的逻辑
        print("\n测试前端解析逻辑:")
        try:
            # 模拟前端代码
            customFieldsData = api_response['data']['custom_fields'] if 'data' in api_response else api_response.get('custom_fields')
            if customFieldsData:
                customFields = json.loads(customFieldsData)
                print(f"✓ 成功解析，字段数量: {len(customFields)}")
                
                # 显示前几个字段
                for i, field in enumerate(customFields[:3]):
                    field_name = field.get('name') or field.get('field_name') or ''
                    print(f"  字段 {i+1}: {field_name}")
                    
                if len(customFields) > 3:
                    print(f"  ... 还有 {len(customFields) - 3} 个字段")
                    
            else:
                print("✗ customFieldsData 为空")
                
        except Exception as e:
            print(f"✗ 解析失败: {str(e)}")

if __name__ == "__main__":
    check_api_structure()
