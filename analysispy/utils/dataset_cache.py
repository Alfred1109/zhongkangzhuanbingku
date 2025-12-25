#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
数据集缓存管理模块
负责缓存和管理数据集
"""

import os
import pandas as pd
import numpy as np
import json
import pickle
import logging
import hashlib
import uuid
from datetime import datetime, timedelta
import shutil

# 配置日志记录器
logger = logging.getLogger(__name__)

# 数据集缓存目录
DATASETS_CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache', 'datasets')
os.makedirs(DATASETS_CACHE_DIR, exist_ok=True)

# 缓存配置
DEFAULT_CACHE_LIFETIME = timedelta(days=7)  # 默认缓存有效期7天

class DatasetCache:
    """数据集缓存管理类，用于缓存和管理数据集"""
    
    @staticmethod
    def cache_dataset(df, dataset_id=None, meta_info=None):
        """
        缓存数据集
        
        参数:
        df: 要缓存的DataFrame
        dataset_id: 数据集ID，如果为None则自动生成
        meta_info: 元数据信息，如数据源、创建时间等
        
        返回:
        str: 缓存ID
        """
        try:
            if not isinstance(df, pd.DataFrame):
                raise ValueError("输入必须是pandas DataFrame")
            
            # 生成缓存ID
            timestamp = datetime.now()
            
            if dataset_id is None:
                # 使用数据内容的哈希值作为ID的一部分
                data_hash = hashlib.md5(pd.util.hash_pandas_object(df).values).hexdigest()[:12]
                dataset_id = f"dataset_{data_hash}_{timestamp.strftime('%Y%m%d%H%M%S')}"
            
            # 创建缓存目录
            cache_dir = os.path.join(DATASETS_CACHE_DIR, dataset_id)
            os.makedirs(cache_dir, exist_ok=True)
            
            # 保存数据集
            data_path = os.path.join(cache_dir, 'dataset.pkl')
            df.to_pickle(data_path)
            
            # 保存元数据
            meta_data = {
                'dataset_id': dataset_id,
                'timestamp': timestamp.isoformat(),
                'rows': len(df),
                'columns': list(df.columns),
                'dtypes': {col: str(df[col].dtype) for col in df.columns},
                'meta_info': meta_info or {},
                'expiry': (timestamp + DEFAULT_CACHE_LIFETIME).isoformat()
            }
            
            meta_path = os.path.join(cache_dir, 'meta.json')
            with open(meta_path, 'w', encoding='utf-8') as f:
                json.dump(meta_data, f, ensure_ascii=False, indent=2)
            
            # 保存数据概览
            preview_path = os.path.join(cache_dir, 'preview.csv')
            df.head(100).to_csv(preview_path, index=False)
            
            logger.info(f"成功缓存数据集: {dataset_id}, 行数: {len(df)}, 列数: {len(df.columns)}")
            return dataset_id
            
        except Exception as e:
            logger.error(f"缓存数据集失败: {str(e)}")
            return None
    
    @staticmethod
    def get_dataset(dataset_id):
        """
        获取缓存的数据集
        
        参数:
        dataset_id: 数据集ID
        
        返回:
        tuple: (DataFrame, meta_data) 或 (None, None)如果缓存不存在
        """
        try:
            cache_dir = os.path.join(DATASETS_CACHE_DIR, dataset_id)
            
            if not os.path.isdir(cache_dir):
                logger.warning(f"数据集缓存目录不存在: {cache_dir}")
                return None, None
            
            # 加载元数据
            meta_path = os.path.join(cache_dir, 'meta.json')
            if not os.path.isfile(meta_path):
                logger.warning(f"数据集元数据不存在: {meta_path}")
                return None, None
            
            with open(meta_path, 'r', encoding='utf-8') as f:
                meta_data = json.load(f)
            
            # 检查缓存是否过期
            expiry = datetime.fromisoformat(meta_data['expiry'])
            if datetime.now() > expiry:
                logger.warning(f"数据集缓存已过期: {dataset_id}")
                return None, meta_data
            
            # 加载数据集
            data_path = os.path.join(cache_dir, 'dataset.pkl')
            if not os.path.isfile(data_path):
                logger.warning(f"数据集文件不存在: {data_path}")
                return None, meta_data
            
            df = pd.read_pickle(data_path)
            logger.info(f"成功加载缓存数据集: {dataset_id}, 行数: {len(df)}, 列数: {len(df.columns)}")
            return df, meta_data
            
        except Exception as e:
            logger.error(f"获取缓存数据集失败: {str(e)}")
            return None, None
    
    @staticmethod
    def get_dataset_preview(dataset_id):
        """
        获取数据集预览
        
        参数:
        dataset_id: 数据集ID
        
        返回:
        DataFrame: 数据集预览（前100行）或None
        """
        try:
            cache_dir = os.path.join(DATASETS_CACHE_DIR, dataset_id)
            preview_path = os.path.join(cache_dir, 'preview.csv')
            
            if not os.path.isfile(preview_path):
                logger.warning(f"数据集预览文件不存在: {preview_path}")
                return None
            
            preview_df = pd.read_csv(preview_path)
            return preview_df
            
        except Exception as e:
            logger.error(f"获取数据集预览失败: {str(e)}")
            return None
    
    @staticmethod
    def delete_dataset(dataset_id):
        """
        删除缓存的数据集
        
        参数:
        dataset_id: 数据集ID
        
        返回:
        bool: 删除是否成功
        """
        try:
            cache_dir = os.path.join(DATASETS_CACHE_DIR, dataset_id)
            
            if not os.path.isdir(cache_dir):
                logger.warning(f"数据集缓存目录不存在: {cache_dir}")
                return False
            
            # 删除缓存目录
            shutil.rmtree(cache_dir)
            logger.info(f"成功删除缓存数据集: {dataset_id}")
            return True
            
        except Exception as e:
            logger.error(f"删除缓存数据集失败: {str(e)}")
            return False
    
    @staticmethod
    def list_cached_datasets():
        """
        列出所有缓存的数据集
        
        返回:
        list: 数据集信息列表
        """
        try:
            datasets = []
            
            for dataset_id in os.listdir(DATASETS_CACHE_DIR):
                cache_dir = os.path.join(DATASETS_CACHE_DIR, dataset_id)
                if not os.path.isdir(cache_dir):
                    continue
                
                meta_path = os.path.join(cache_dir, 'meta.json')
                if os.path.isfile(meta_path):
                    try:
                        with open(meta_path, 'r', encoding='utf-8') as f:
                            meta_data = json.load(f)
                        
                        # 检查是否过期
                        expiry = datetime.fromisoformat(meta_data['expiry'])
                        is_expired = datetime.now() > expiry
                        
                        datasets.append({
                            'dataset_id': dataset_id,
                            'timestamp': meta_data['timestamp'],
                            'rows': meta_data['rows'],
                            'columns': len(meta_data['columns']),
                            'expired': is_expired,
                            'expiry': meta_data['expiry']
                        })
                    except Exception as e:
                        logger.warning(f"读取数据集元数据失败: {meta_path}, 错误: {str(e)}")
            
            # 按时间戳排序，最新的在前
            datasets.sort(key=lambda x: x['timestamp'], reverse=True)
            return datasets
            
        except Exception as e:
            logger.error(f"列出缓存数据集失败: {str(e)}")
            return []
    
    @staticmethod
    def cleanup_expired_datasets(days=None):
        """
        清理过期数据集
        
        参数:
        days: 过期天数，默认使用DEFAULT_CACHE_LIFETIME
        
        返回:
        int: 清理的数据集数量
        """
        try:
            if days is None:
                expiry_delta = DEFAULT_CACHE_LIFETIME
            else:
                expiry_delta = timedelta(days=days)
            
            expiry_date = datetime.now() - expiry_delta
            count = 0
            
            for dataset_id in os.listdir(DATASETS_CACHE_DIR):
                cache_dir = os.path.join(DATASETS_CACHE_DIR, dataset_id)
                if not os.path.isdir(cache_dir):
                    continue
                
                meta_path = os.path.join(cache_dir, 'meta.json')
                if os.path.isfile(meta_path):
                    try:
                        with open(meta_path, 'r', encoding='utf-8') as f:
                            meta_data = json.load(f)
                        
                        timestamp = datetime.fromisoformat(meta_data['timestamp'])
                        if timestamp < expiry_date:
                            shutil.rmtree(cache_dir)
                            count += 1
                            logger.debug(f"清理过期数据集: {dataset_id}")
                    except Exception as e:
                        logger.warning(f"读取数据集元数据失败: {meta_path}, 错误: {str(e)}")
            
            logger.info(f"清理了{count}个过期数据集")
            return count
            
        except Exception as e:
            logger.error(f"清理过期数据集失败: {str(e)}")
            return 0 