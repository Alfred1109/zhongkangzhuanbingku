#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
添加API key字段的数据库迁移脚本
"""

from app import app, db
from sqlalchemy import text

def migrate_add_api_key_fields():
    """添加用户表的API key字段"""
    print("正在添加用户表API key字段...")
    
    # 检查是否需要添加api_key列
    try:
        db.session.execute(text("SELECT api_key FROM user LIMIT 1"))
        print("api_key字段已存在，跳过")
    except:
        print("添加api_key字段...")
        db.session.execute(text("ALTER TABLE user ADD COLUMN api_key VARCHAR(64) UNIQUE"))
    
    # 检查是否需要添加api_key_created_at列
    try:
        db.session.execute(text("SELECT api_key_created_at FROM user LIMIT 1"))
        print("api_key_created_at字段已存在，跳过")
    except:
        print("添加api_key_created_at字段...")
        db.session.execute(text("ALTER TABLE user ADD COLUMN api_key_created_at DATETIME"))
    
    db.session.commit()
    print("用户表API key字段添加完成")

if __name__ == "__main__":
    # 在应用上下文中执行操作
    with app.app_context():
        migrate_add_api_key_fields()
        print("API key字段迁移完成！")
