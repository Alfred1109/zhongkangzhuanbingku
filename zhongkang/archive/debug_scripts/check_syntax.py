#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
检查app.py的语法
"""

import ast
import sys

def check_syntax():
    """检查语法"""
    try:
        with open('app.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 尝试解析语法
        ast.parse(content)
        print("✅ app.py 语法正确")
        
        # 尝试导入模块
        try:
            import app
            print("✅ app.py 导入成功")
            
            # 检查路由
            routes = []
            for rule in app.app.url_map.iter_rules():
                if 'doctor' in rule.rule:
                    routes.append(f"{rule.rule} -> {rule.endpoint}")
            
            print(f"✅ 找到 {len(routes)} 个医生路由:")
            for route in routes:
                print(f"  {route}")
                
        except Exception as e:
            print(f"❌ 导入失败: {e}")
            import traceback
            traceback.print_exc()
            
    except SyntaxError as e:
        print(f"❌ 语法错误: {e}")
        print(f"行号: {e.lineno}")
        print(f"位置: {e.offset}")
        
        # 显示错误行的上下文
        if e.lineno:
            with open('app.py', 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            start = max(0, e.lineno - 3)
            end = min(len(lines), e.lineno + 2)
            
            print("\\n错误上下文:")
            for i in range(start, end):
                marker = ">>> " if i + 1 == e.lineno else "    "
                print(f"{marker}{i+1:4d}: {lines[i].rstrip()}")
    
    except Exception as e:
        print(f"❌ 其他错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_syntax()
