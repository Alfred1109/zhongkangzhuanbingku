#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
数据库工具模块
用于连接SQLite数据库、获取数据表列表和执行查询
"""

import os
import sqlite3
import pandas as pd
from typing import List, Dict, Tuple, Optional, Union, Any


class DatabaseManager:
    """数据库管理类，处理与SQLite数据库的交互"""
    
    def __init__(self):
        """初始化数据库管理器"""
        self.conn = None
        self.cursor = None
        self.db_path = ""
        self.connected = False

    def connect(self, db_path: str) -> bool:
        """
        连接到SQLite数据库
        
        Args:
            db_path: 数据库文件路径
            
        Returns:
            bool: 连接是否成功
        """
        try:
            # 检查文件是否存在
            if not os.path.exists(db_path):
                return False
                
            # 建立连接
            self.conn = sqlite3.connect(db_path)
            self.cursor = self.conn.cursor()
            self.db_path = db_path
            self.connected = True
            return True
        except sqlite3.Error:
            self.connected = False
            return False
    
    def disconnect(self) -> None:
        """断开数据库连接"""
        if self.conn:
            self.conn.close()
            self.connected = False
            self.conn = None
            self.cursor = None
    
    def is_connected(self) -> bool:
        """
        检查是否已连接到数据库
        
        Returns:
            bool: 是否已连接
        """
        return self.connected
    
    def get_table_names(self) -> List[str]:
        """
        获取数据库中所有表名
        
        Returns:
            List[str]: 表名列表
        """
        if not self.is_connected():
            return []
            
        try:
            # 查询SQLite主表获取所有用户表
            query = """
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
            self.cursor.execute(query)
            tables = [row[0] for row in self.cursor.fetchall()]
            return tables
        except sqlite3.Error:
            return []
    
    def get_table_schema(self, table_name: str) -> List[Tuple[str, str]]:
        """
        获取表结构信息
        
        Args:
            table_name: 表名
            
        Returns:
            List[Tuple[str, str]]: 列名和类型元组列表
        """
        if not self.is_connected():
            return []
            
        try:
            # PRAGMA table_info返回表结构信息
            query = f"PRAGMA table_info({table_name})"
            self.cursor.execute(query)
            # 返回列名和类型
            schema = [(row[1], row[2]) for row in self.cursor.fetchall()]
            return schema
        except sqlite3.Error:
            return []
    
    def get_table_preview(self, table_name: str, limit: int = 100) -> pd.DataFrame:
        """
        获取表数据预览
        
        Args:
            table_name: 表名
            limit: 返回的最大行数
            
        Returns:
            pd.DataFrame: 包含预览数据的DataFrame
        """
        if not self.is_connected():
            return pd.DataFrame()
            
        try:
            query = f"SELECT * FROM {table_name} LIMIT {limit}"
            df = pd.read_sql_query(query, self.conn)
            return df
        except (sqlite3.Error, pd.io.sql.DatabaseError):
            return pd.DataFrame()
    
    def get_table_data(self, table_name: str, limit: int = 1000) -> pd.DataFrame:
        """获取表数据，默认读取1000行"""
        return self.get_table_preview(table_name, limit)
    
    def execute_query(self, query: str, params: Optional[Tuple] = None) -> pd.DataFrame:
        """
        执行SQL查询并返回结果
        
        Args:
            query: SQL查询字符串
            params: 查询参数
            
        Returns:
            pd.DataFrame: 查询结果DataFrame
        """
        if not self.is_connected():
            return pd.DataFrame()
            
        try:
            if params:
                df = pd.read_sql_query(query, self.conn, params=params)
            else:
                df = pd.read_sql_query(query, self.conn)
            return df
        except (sqlite3.Error, pd.io.sql.DatabaseError) as e:
            print(f"查询执行错误: {e}")
            return pd.DataFrame()
    
    def get_row_count(self, table_name: str) -> int:
        """
        获取表的行数
        
        Args:
            table_name: 表名
            
        Returns:
            int: 表的行数
        """
        if not self.is_connected():
            return 0
            
        try:
            query = f"SELECT COUNT(*) FROM {table_name}"
            self.cursor.execute(query)
            count = self.cursor.fetchone()[0]
            return count
        except sqlite3.Error:
            return 0
    
    def get_column_stats(self, table_name: str, column_name: str) -> Dict[str, Any]:
        """
        获取单个列的基本统计信息
        
        Args:
            table_name: 表名
            column_name: 列名
            
        Returns:
            Dict[str, Any]: 包含统计信息的字典
        """
        if not self.is_connected():
            return {}
            
        try:
            # 获取列类型
            schema = self.get_table_schema(table_name)
            col_type = next((t for c, t in schema if c == column_name), None)
            
            if col_type is None:
                return {}
                
            # 如果是数值类型，计算统计量
            if col_type.upper() in ('INTEGER', 'REAL', 'FLOAT', 'DOUBLE', 'NUMERIC'):
                query = f"""
                SELECT 
                    COUNT({column_name}) as count,
                    AVG({column_name}) as mean,
                    MIN({column_name}) as min,
                    MAX({column_name}) as max,
                    SUM({column_name}) as sum
                FROM {table_name}
                WHERE {column_name} IS NOT NULL
                """
                self.cursor.execute(query)
                result = dict(zip(['count', 'mean', 'min', 'max', 'sum'], self.cursor.fetchone()))
                
                # 计算中位数
                query_median = f"""
                SELECT {column_name} 
                FROM {table_name} 
                WHERE {column_name} IS NOT NULL
                ORDER BY {column_name}
                """
                df = pd.read_sql_query(query_median, self.conn)
                result['median'] = df[column_name].median()
                
                # 计算标准差
                result['std'] = df[column_name].std()
                
                return result
            
            # 如果是文本类型，返回不同值计数
            else:
                query = f"""
                SELECT COUNT(DISTINCT {column_name}) as unique_count,
                       COUNT({column_name}) as count
                FROM {table_name}
                WHERE {column_name} IS NOT NULL
                """
                self.cursor.execute(query)
                unique_count, count = self.cursor.fetchone()
                
                return {
                    'count': count,
                    'unique_count': unique_count,
                }
        except (sqlite3.Error, pd.io.sql.DatabaseError):
            return {}
    
    def get_tables_info(self) -> List[Dict[str, Any]]:
        """
        获取所有表的基本信息
        
        Returns:
            List[Dict[str, Any]]: 表信息列表
        """
        if not self.is_connected():
            return []
            
        tables_info = []
        table_names = self.get_table_names()
        
        for table_name in table_names:
            # 获取表的行数
            row_count = self.get_row_count(table_name)
            
            # 获取表结构
            schema = self.get_table_schema(table_name)
            
            tables_info.append({
                'name': table_name,
                'rows': row_count,
                'columns': len(schema),
                'schema': schema
            })
            
        return tables_info


# 全局单例实例
db_manager = DatabaseManager()

# 为方便直接调用的函数
def connect_db(db_path: str) -> bool:
    """
    连接到数据库
    
    Args:
        db_path: 数据库文件路径
        
    Returns:
        bool: 连接是否成功
    """
    return db_manager.connect(db_path)

def get_table_names() -> List[str]:
    """获取所有表名"""
    return db_manager.get_table_names()

def get_table_preview(table_name: str, limit: int = 100) -> pd.DataFrame:
    """获取表数据预览"""
    return db_manager.get_table_preview(table_name, limit)

def get_table_data(table_name: str, limit: int = 1000) -> pd.DataFrame:
    """获取表数据，默认读取1000行"""
    return db_manager.get_table_preview(table_name, limit)

def execute_query(query: str, params: Optional[Tuple] = None) -> pd.DataFrame:
    """执行SQL查询"""
    return db_manager.execute_query(query, params)

def get_table_schema(table_name: str) -> List[Tuple[str, str]]:
    """获取表结构"""
    return db_manager.get_table_schema(table_name)

def is_connected() -> bool:
    """检查是否已连接"""
    return db_manager.is_connected()

def disconnect_db() -> None:
    """断开数据库连接"""
    db_manager.disconnect()

def get_tables_info() -> List[Dict[str, Any]]:
    """获取所有表信息"""
    return db_manager.get_tables_info()

def get_column_stats(table_name: str, column_name: str) -> Dict[str, Any]:
    """获取列统计信息"""
    return db_manager.get_column_stats(table_name, column_name) 