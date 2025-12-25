#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
数据转换层集成模块
整合数据转换、缓存管理和临时文件管理功能
"""

import os
import pandas as pd
import numpy as np
import logging
from datetime import datetime
import uuid

# 导入相关模块
from analysispy.utils.data_conversion import DataConversion, ResultCache
from analysispy.utils.temp_file_manager import TempFileManager
from analysispy.utils.dataset_cache import DatasetCache
from analysispy.utils import db

# 配置日志记录器
logger = logging.getLogger(__name__)

class DataLayer:
    """数据转换层集成类，提供统一的数据处理接口"""
    
    @staticmethod
    def get_dataset(dataset_id, use_cache=True):
        """
        获取数据集，优先从缓存获取，如果缓存不存在或过期则从数据库获取
        
        参数:
        dataset_id: 数据集ID
        use_cache: 是否使用缓存
        
        返回:
        DataFrame: 数据集DataFrame
        """
        try:
            # 尝试从缓存获取
            if use_cache:
                df, meta = DatasetCache.get_dataset(dataset_id)
                if df is not None:
                    logger.info(f"从缓存加载数据集: {dataset_id}")
                    return df
            
            # 从数据库获取
            logger.info(f"从数据库加载数据集: {dataset_id}")
            
            # 这里需要根据实际项目的数据库结构进行调整
            # 假设有一个从数据库获取数据集的函数
            from models import DataSet
            from datasources import get_dataset_data
            
            # 获取数据集
            dataset = DataSet.query.get(dataset_id)
            if not dataset:
                logger.error(f"数据集不存在: {dataset_id}")
                return None
            
            # 获取数据集数据
            dataset_data = get_dataset_data(dataset_id)
            if not dataset_data:
                logger.error(f"获取数据集数据失败: {dataset_id}")
                return None
            
            # 转换为DataFrame
            df = DataConversion.convert_to_dataframe(dataset_data)
            if df is None:
                logger.error(f"数据格式转换失败: {dataset_id}")
                return None
            
            # 缓存数据集
            if use_cache:
                meta_info = {
                    'source': 'database',
                    'original_id': dataset_id,
                    'name': dataset.name if hasattr(dataset, 'name') else None,
                    'description': dataset.description if hasattr(dataset, 'description') else None
                }
                DatasetCache.cache_dataset(df, dataset_id=f"db_{dataset_id}", meta_info=meta_info)
            
            return df
            
        except Exception as e:
            logger.error(f"获取数据集失败: {str(e)}")
            return None
    
    @staticmethod
    def get_dataset_preview(dataset_id):
        """
        获取数据集预览
        
        参数:
        dataset_id: 数据集ID
        
        返回:
        DataFrame: 数据集预览
        """
        try:
            # 尝试从缓存获取预览
            preview_df = DatasetCache.get_dataset_preview(f"db_{dataset_id}")
            if preview_df is not None:
                return preview_df
            
            # 如果缓存中没有，获取完整数据集并返回前100行
            df = DataLayer.get_dataset(dataset_id)
            if df is not None:
                return df.head(100)
            
            return None
            
        except Exception as e:
            logger.error(f"获取数据集预览失败: {str(e)}")
            return None
    
    @staticmethod
    def create_temp_db(df, table_name='dataset'):
        """
        创建临时SQLite数据库
        
        参数:
        df: 数据集DataFrame
        table_name: 表名
        
        返回:
        tuple: (db_path, table_name)
        """
        try:
            # 生成唯一ID
            db_id = str(uuid.uuid4())
            db_path = TempFileManager.create_temp_file(prefix='temp_db_', suffix='.db')
            
            # 连接到数据库
            import sqlite3
            conn = sqlite3.connect(db_path)
            
            # 写入数据
            df.to_sql(table_name, conn, if_exists='replace', index=False)
            conn.close()
            
            logger.info(f"创建临时数据库: {db_path}, 表: {table_name}")
            return db_path, table_name
            
        except Exception as e:
            logger.error(f"创建临时数据库错误: {str(e)}")
            return None, None
    
    @staticmethod
    def save_analysis_result(result_data, analysis_type, parameters=None, meta_info=None, output_format=None):
        """
        保存分析结果
        
        参数:
        result_data: 分析结果数据
        analysis_type: 分析类型
        parameters: 分析参数
        meta_info: 元数据信息
        output_format: 输出格式，如'json', 'csv', 'excel'等
        
        返回:
        dict: 包含缓存ID和结果文件路径的字典
        """
        try:
            # 缓存结果
            cache_id = ResultCache.cache_result(result_data, analysis_type, parameters, meta_info)
            
            result = {
                'cache_id': cache_id,
                'timestamp': datetime.now().isoformat(),
                'analysis_type': analysis_type
            }
            
            # 如果指定了输出格式，生成相应格式的结果文件
            if output_format:
                if isinstance(result_data, pd.DataFrame):
                    # 对DataFrame类型的结果进行格式转换
                    file_path = TempFileManager.create_temp_file(
                        prefix=f"{analysis_type}_result_",
                        suffix=f".{output_format}"
                    )
                    
                    output_path = DataConversion.dataframe_to_format(
                        result_data,
                        output_format,
                        file_path
                    )
                    
                    result['output_file'] = output_path
                    result['output_format'] = output_format
                
                elif isinstance(result_data, dict) and output_format == 'json':
                    # 对字典类型的结果转换为JSON
                    import json
                    file_path = TempFileManager.create_temp_file(
                        prefix=f"{analysis_type}_result_",
                        suffix=".json",
                        content=json.dumps(result_data, ensure_ascii=False, indent=2)
                    )
                    
                    result['output_file'] = file_path
                    result['output_format'] = 'json'
            
            return result
            
        except Exception as e:
            logger.error(f"保存分析结果失败: {str(e)}")
            return {'error': str(e)}
    
    @staticmethod
    def cleanup():
        """
        清理过期的缓存和临时文件
        
        返回:
        dict: 清理结果
        """
        try:
            # 清理过期结果缓存
            results_count = ResultCache.cleanup_expired_cache()
            
            # 清理过期数据集缓存
            datasets_count = DatasetCache.cleanup_expired_datasets()
            
            # 清理临时文件
            files_count = TempFileManager.cleanup_old_files()
            
            return {
                'results_cleaned': results_count,
                'datasets_cleaned': datasets_count,
                'temp_files_cleaned': files_count,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"清理缓存和临时文件失败: {str(e)}")
            return {'error': str(e)} 