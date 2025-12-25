#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
添加API key字段的数据库迁移脚本（简化版）
"""

import sqlite3
import os

def migrate_add_api_key_fields():
    """添加用户表的API key字段"""
    db_path = os.path.join('instance', 'zl_geniusmedvault.db')
    
    if not os.path.exists(db_path):
        print(f"数据库文件不存在: {db_path}")
        return
    
    print(f"连接到数据库: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # 检查是否需要添加api_key列
        cursor.execute("PRAGMA table_info(user)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'api_key' not in columns:
            print("添加api_key字段...")
            cursor.execute("ALTER TABLE user ADD COLUMN api_key VARCHAR(64)")
        else:
            print("api_key字段已存在，跳过")
        
        if 'api_key_created_at' not in columns:
            print("添加api_key_created_at字段...")
            cursor.execute("ALTER TABLE user ADD COLUMN api_key_created_at DATETIME")
        else:
            print("api_key_created_at字段已存在，跳过")
        
        conn.commit()
        print("用户表API key字段添加完成")
        
    except Exception as e:
        print(f"迁移过程中出错: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate_add_api_key_fields()
    print("API key字段迁移完成！")
