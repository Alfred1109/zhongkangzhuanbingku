#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
数据转换层
负责项目数据库与analysispy数据格式转换，结果缓存和临时文件管理
"""

import os
import pandas as pd
import numpy as np
import json
import pickle
import logging
import tempfile
import shutil
import uuid
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3

# 配置日志记录器
logger = logging.getLogger(__name__)

# 缓存目录配置
CACHE_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache')
RESULTS_CACHE_DIR = os.path.join(CACHE_ROOT, 'results')
TEMP_FILES_DIR = os.path.join(CACHE_ROOT, 'temp')
DATASETS_CACHE_DIR = os.path.join(CACHE_ROOT, 'datasets')

# 确保缓存目录存在
os.makedirs(RESULTS_CACHE_DIR, exist_ok=True)
os.makedirs(TEMP_FILES_DIR, exist_ok=True)
os.makedirs(DATASETS_CACHE_DIR, exist_ok=True)

# 缓存配置
DEFAULT_CACHE_LIFETIME = timedelta(days=7)  # 默认缓存有效期7天

class DataConversion:
    """数据转换层主类，处理数据格式转换和缓存管理"""
    
    @staticmethod
    def convert_to_dataframe(source_data, data_format=None):
        """
        将各种格式的源数据转换为pandas DataFrame
        
        参数:
        source_data: 源数据，可以是字典、列表、文件路径等
        data_format: 数据格式，可选'dict', 'list', 'json', 'csv', 'excel', 'sql', None(自动检测)
        
        返回:
        DataFrame: 转换后的DataFrame对象
        """
        try:
            # 如果已经是DataFrame，直接返回
            if isinstance(source_data, pd.DataFrame):
                return source_data
            
            # 自动检测格式
            if data_format is None:
                if isinstance(source_data, dict):
                    data_format = 'dict'
                elif isinstance(source_data, list):
                    data_format = 'list'
                elif isinstance(source_data, str):
                    if source_data.endswith('.json'):
                        data_format = 'json'
                    elif source_data.endswith('.csv'):
                        data_format = 'csv'
                    elif source_data.endswith(('.xls', '.xlsx')):
                        data_format = 'excel'
                    elif source_data.endswith(('.db', '.sqlite')):
                        data_format = 'sql'
                else:
                    raise ValueError("无法自动检测数据格式")
            
            # 根据格式进行转换
            if data_format == 'dict':
                return pd.DataFrame.from_dict(source_data)
            elif data_format == 'list':
                return pd.DataFrame(source_data)
            elif data_format == 'json':
                if isinstance(source_data, str):
                    if os.path.isfile(source_data):
                        return pd.read_json(source_data)
                    else:
                        return pd.read_json(source_data, lines=True)
                else:
                    return pd.DataFrame(json.loads(source_data))
            elif data_format == 'csv':
                return pd.read_csv(source_data)
            elif data_format == 'excel':
                return pd.read_excel(source_data)
            elif data_format == 'sql' and isinstance(source_data, str):
                conn = sqlite3.connect(source_data)
                # 假设只有一个表
                tables = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table';", conn)
                if len(tables) > 0:
                    table_name = tables.iloc[0]['name']
                    df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
                    conn.close()
                    return df
                conn.close()
                raise ValueError("SQL数据库没有表")
            else:
                raise ValueError(f"不支持的数据格式: {data_format}")
                
        except Exception as e:
            logger.error(f"数据转换错误: {str(e)}")
            raise ValueError(f"数据转换错误: {str(e)}")
    
    @staticmethod
    def dataframe_to_format(df, output_format, file_path=None):
        """
        将DataFrame转换为指定格式
        
        参数:
        df: 源DataFrame
        output_format: 目标格式，'dict', 'list', 'json', 'csv', 'excel', 'sql'
        file_path: 如果需要输出到文件，提供文件路径
        
        返回:
        转换后的数据或文件路径
        """
        try:
            if not isinstance(df, pd.DataFrame):
                raise ValueError("输入必须是pandas DataFrame")
            
            if output_format == 'dict':
                return df.to_dict(orient='records')
            elif output_format == 'list':
                return df.values.tolist()
            elif output_format == 'json':
                if file_path:
                    df.to_json(file_path, orient='records')
                    return file_path
                else:
                    return df.to_json(orient='records')
            elif output_format == 'csv':
                if file_path:
                    df.to_csv(file_path, index=False)
                    return file_path
                else:
                    return df.to_csv(index=False)
            elif output_format == 'excel':
                if not file_path:
                    raise ValueError("Excel格式需要提供文件路径")
                df.to_excel(file_path, index=False)
                return file_path
            elif output_format == 'sql':
                if not file_path:
                    raise ValueError("SQL格式需要提供文件路径")
                conn = sqlite3.connect(file_path)
                df.to_sql('data', conn, if_exists='replace', index=False)
                conn.close()
                return file_path
            else:
                raise ValueError(f"不支持的输出格式: {output_format}")
                
        except Exception as e:
            logger.error(f"格式转换错误: {str(e)}")
            raise ValueError(f"格式转换错误: {str(e)}")


class ResultCache:
    """分析结果缓存管理类，用于保存和加载分析结果"""
    
    @staticmethod
    def cache_result(result_data, analysis_type, parameters=None, meta_info=None):
        """
        缓存分析结果
        
        参数:
        result_data: 要缓存的结果数据，可以是DataFrame、字典、列表等
        analysis_type: 分析类型，如'descriptive', 'regression', 'timeseries'等
        parameters: 分析参数，用于生成缓存键
        meta_info: 元数据信息，如数据集ID、变量名称等
        
        返回:
        str: 缓存ID
        """
        try:
            # 生成缓存ID
            timestamp = datetime.now()
            params_hash = hashlib.md5(json.dumps(parameters or {}, sort_keys=True).encode()).hexdigest()
            cache_id = f"{analysis_type}_{params_hash}_{timestamp.strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}"
            
            # 创建缓存目录
            cache_dir = os.path.join(RESULTS_CACHE_DIR, analysis_type, cache_id)
            os.makedirs(cache_dir, exist_ok=True)
            
            # 保存结果数据
            data_path = os.path.join(cache_dir, 'result_data.pkl')
            with open(data_path, 'wb') as f:
                pickle.dump(result_data, f)
            
            # 保存元数据
            meta_data = {
                'analysis_type': analysis_type,
                'timestamp': timestamp.isoformat(),
                'parameters': parameters,
                'meta_info': meta_info,
                'cache_id': cache_id,
                'expiry': (timestamp + DEFAULT_CACHE_LIFETIME).isoformat()
            }
            
            meta_path = os.path.join(cache_dir, 'meta.json')
            with open(meta_path, 'w', encoding='utf-8') as f:
                json.dump(meta_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"成功缓存分析结果: {cache_id}")
            return cache_id
            
        except Exception as e:
            logger.error(f"缓存结果失败: {str(e)}")
            return None
    
    @staticmethod
    def get_result(cache_id):
        """
        根据缓存ID获取分析结果
        
        参数:
        cache_id: 缓存ID
        
        返回:
        tuple: (result_data, meta_data) 或 (None, None)如果缓存不存在
        """
        try:
            # 解析缓存ID以确定目录
            parts = cache_id.split('_')
            if len(parts) < 4:
                logger.error(f"无效的缓存ID格式: {cache_id}")
                return None, None
            
            analysis_type = parts[0]
            cache_dir = os.path.join(RESULTS_CACHE_DIR, analysis_type, cache_id)
            
            if not os.path.isdir(cache_dir):
                logger.warning(f"缓存目录不存在: {cache_dir}")
                return None, None
            
            # 加载元数据
            meta_path = os.path.join(cache_dir, 'meta.json')
            if not os.path.isfile(meta_path):
                logger.warning(f"缓存元数据不存在: {meta_path}")
                return None, None
            
            with open(meta_path, 'r', encoding='utf-8') as f:
                meta_data = json.load(f)
            
            # 检查缓存是否过期
            expiry = datetime.fromisoformat(meta_data['expiry'])
            if datetime.now() > expiry:
                logger.warning(f"缓存已过期: {cache_id}")
                # 可以选择删除过期缓存，但这里只返回None
                return None, None
            
            # 加载结果数据
            data_path = os.path.join(cache_dir, 'result_data.pkl')
            if not os.path.isfile(data_path):
                logger.warning(f"缓存数据不存在: {data_path}")
                return None, None
            
            with open(data_path, 'rb') as f:
                result_data = pickle.load(f)
            
            return result_data, meta_data
            
        except Exception as e:
            logger.error(f"获取缓存结果失败: {str(e)}")
            return None, None
    
    @staticmethod
    def delete_result(cache_id):
        """
        删除缓存结果
        
        参数:
        cache_id: 缓存ID
        
        返回:
        bool: 删除是否成功
        """
        try:
            # 解析缓存ID以确定目录
            parts = cache_id.split('_')
            if len(parts) < 4:
                logger.error(f"无效的缓存ID格式: {cache_id}")
                return False
            
            analysis_type = parts[0]
            cache_dir = os.path.join(RESULTS_CACHE_DIR, analysis_type, cache_id)
            
            if not os.path.isdir(cache_dir):
                logger.warning(f"缓存目录不存在: {cache_dir}")
                return False
            
            # 删除缓存目录
            shutil.rmtree(cache_dir)
            logger.info(f"成功删除缓存结果: {cache_id}")
            return True
            
        except Exception as e:
            logger.error(f"删除缓存结果失败: {str(e)}")
            return False
    
    @staticmethod
    def cleanup_expired_cache(days=None):
        """
        清理过期缓存
        
        参数:
        days: 过期天数，默认使用DEFAULT_CACHE_LIFETIME
        
        返回:
        int: 清理的缓存条目数
        """
        try:
            if days is None:
                expiry_delta = DEFAULT_CACHE_LIFETIME
            else:
                expiry_delta = timedelta(days=days)
            
            expiry_date = datetime.now() - expiry_delta
            count = 0
            
            # 遍历所有分析类型目录
            for analysis_type_dir in os.listdir(RESULTS_CACHE_DIR):
                type_path = os.path.join(RESULTS_CACHE_DIR, analysis_type_dir)
                if not os.path.isdir(type_path):
                    continue
                
                # 遍历每个缓存条目
                for cache_id in os.listdir(type_path):
                    cache_dir = os.path.join(type_path, cache_id)
                    meta_path = os.path.join(cache_dir, 'meta.json')
                    
                    # 检查元数据
                    if os.path.isfile(meta_path):
                        try:
                            with open(meta_path, 'r', encoding='utf-8') as f:
                                meta_data = json.load(f)
                            
                            timestamp = datetime.fromisoformat(meta_data['timestamp'])
                            if timestamp < expiry_date:
                                shutil.rmtree(cache_dir)
                                count += 1
                                logger.debug(f"清理过期缓存: {cache_id}")
                        except Exception as e:
                            logger.warning(f"读取缓存元数据失败: {meta_path}, 错误: {str(e)}")
                    else:
                        # 没有元数据的可能是损坏的缓存，也清理掉
                        shutil.rmtree(cache_dir)
                        count += 1
                        logger.debug(f"清理无元数据缓存: {cache_dir}")
            
            logger.info(f"清理了{count}个过期缓存条目")
            return count
            
        except Exception as e:
            logger.error(f"清理过期缓存失败: {str(e)}")
            return 0 