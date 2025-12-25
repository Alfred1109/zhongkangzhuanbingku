#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import shutil
import time
from datetime import datetime

def clear_logs():
    """清空所有日志文件并创建新的空日志文件"""
    print("正在清理日志文件...")
    
    # 日志目录
    log_dir = "logs"
    
    # 确保logs目录存在
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
        print(f"创建日志目录: {log_dir}")
    
    # 当前年份
    current_year = datetime.now().strftime('%Y')
    year_log_dir = os.path.join(log_dir, current_year)
    
    # 确保年份目录存在
    if not os.path.exists(year_log_dir):
        os.makedirs(year_log_dir)
        print(f"创建年份日志目录: {year_log_dir}")
    
    # 备份目录
    backup_dir = os.path.join(year_log_dir, "backup_" + datetime.now().strftime('%Y%m%d_%H%M%S'))
    
    # 创建备份目录
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)
        print(f"创建备份目录: {backup_dir}")
    
    # 获取当前日期作为文件名前缀
    date_prefix = datetime.now().strftime('%Y%m%d')
    
    # 日志文件列表
    log_files = [
        f"{date_prefix}-system.log",
        f"{date_prefix}-access.log",
        f"{date_prefix}-error.log",
        f"{date_prefix}-audit.log"
    ]
    
    # 添加旧的sys.log格式
    log_files.append(f"{date_prefix}-sys.log")
    
    # 备份并清空日志文件
    for log_file in log_files:
        log_path = os.path.join(year_log_dir, log_file)
        
        # 如果文件存在，备份它
        if os.path.exists(log_path):
            try:
                # 复制到备份目录
                backup_path = os.path.join(backup_dir, log_file)
                shutil.copy2(log_path, backup_path)
                print(f"已备份: {log_path} -> {backup_path}")
                
                # 尝试删除原文件
                try:
                    os.remove(log_path)
                    print(f"已删除: {log_path}")
                except PermissionError:
                    print(f"无法删除文件(可能正在使用): {log_path}")
                    # 尝试清空文件内容
                    try:
                        with open(log_path, 'w', encoding='utf-8') as f:
                            f.write("")
                        print(f"已清空文件内容: {log_path}")
                    except Exception as e:
                        print(f"清空文件内容失败: {log_path}, 错误: {e}")
            except Exception as e:
                print(f"备份文件失败: {log_path}, 错误: {e}")
        
        # 创建新的空日志文件
        try:
            with open(log_path, 'w', encoding='utf-8') as f:
                # 添加一行表示日志已重置
                reset_message = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} [INFO] 日志已重置\n"
                f.write(reset_message)
            print(f"创建新日志文件: {log_path}")
        except Exception as e:
            print(f"创建新日志文件失败: {log_path}, 错误: {e}")
    
    print("\n日志清理完成!")
    print(f"旧日志已备份到: {backup_dir}")
    print("新日志文件已创建，使用UTF-8编码。")

if __name__ == "__main__":
    try:
        clear_logs()
    except Exception as e:
        print(f"清理日志时发生错误: {e}")
    
    # 在Windows中，添加一个暂停，以便用户查看输出
    if os.name == 'nt':
        print("\n按回车键退出...")
        input()
