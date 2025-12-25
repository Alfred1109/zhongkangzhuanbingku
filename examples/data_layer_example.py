#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
数据转换层使用示例
展示如何使用数据转换层的各种功能
"""

import os
import sys
import pandas as pd
import numpy as np
import logging
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# 导入数据转换层
from analysispy.utils.data_conversion import DataConversion, ResultCache
from analysispy.utils.temp_file_manager import TempFileManager
from analysispy.utils.dataset_cache import DatasetCache
from analysispy.utils.data_layer import DataLayer

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def demo_data_conversion():
    """演示数据格式转换功能"""
    logger.info("=== 数据格式转换示例 ===")
    
    # 创建示例数据
    data = {
        'id': [1, 2, 3, 4, 5],
        'name': ['Alice', 'Bob', 'Charlie', 'David', 'Eva'],
        'age': [25, 30, 35, 40, 45],
        'score': [85.5, 90.0, 78.5, 92.5, 88.0]
    }
    
    # 转换为DataFrame
    logger.info("将字典转换为DataFrame")
    df = DataConversion.convert_to_dataframe(data)
    print(df.head())
    
    # 将DataFrame转换为不同格式
    logger.info("将DataFrame转换为JSON")
    json_data = DataConversion.dataframe_to_format(df, 'json')
    print(json_data[:100] + "...")
    
    # 创建临时文件并保存CSV
    temp_csv = TempFileManager.create_temp_file(prefix='demo_', suffix='.csv')
    logger.info(f"将DataFrame保存为CSV: {temp_csv}")
    DataConversion.dataframe_to_format(df, 'csv', temp_csv)
    
    # 从CSV重新加载
    logger.info("从CSV重新加载DataFrame")
    df2 = DataConversion.convert_to_dataframe(temp_csv)
    print(df2.head())
    
    return df

def demo_dataset_cache(df):
    """演示数据集缓存功能"""
    logger.info("\n=== 数据集缓存示例 ===")
    
    # 缓存数据集
    meta_info = {
        'source': 'demo',
        'description': '示例数据集',
        'created_by': 'data_layer_example.py'
    }
    
    logger.info("缓存数据集")
    dataset_id = DatasetCache.cache_dataset(df, meta_info=meta_info)
    logger.info(f"数据集缓存ID: {dataset_id}")
    
    # 获取缓存的数据集
    logger.info("获取缓存的数据集")
    cached_df, meta = DatasetCache.get_dataset(dataset_id)
    print(f"数据集行数: {len(cached_df)}, 列数: {len(cached_df.columns)}")
    print(f"元数据: {meta['meta_info']}")
    
    # 获取数据集预览
    logger.info("获取数据集预览")
    preview = DatasetCache.get_dataset_preview(dataset_id)
    print(preview.head(3))
    
    # 列出所有缓存的数据集
    logger.info("列出所有缓存的数据集")
    datasets = DatasetCache.list_cached_datasets()
    for ds in datasets[:3]:  # 只显示前3个
        print(f"ID: {ds['dataset_id']}, 行数: {ds['rows']}, 列数: {ds['columns']}")
    
    return dataset_id

def demo_result_cache(df):
    """演示结果缓存功能"""
    logger.info("\n=== 结果缓存示例 ===")
    
    # 模拟一个分析结果
    result = {
        'summary': {
            'mean': df['age'].mean(),
            'median': df['age'].median(),
            'std': df['age'].std()
        },
        'correlation': df.corr().to_dict(),
        'timestamp': datetime.now().isoformat()
    }
    
    # 缓存结果
    logger.info("缓存分析结果")
    parameters = {'dataset': 'demo', 'variables': ['age', 'score']}
    cache_id = ResultCache.cache_result(
        result_data=result,
        analysis_type='descriptive',
        parameters=parameters,
        meta_info={'description': '示例分析结果'}
    )
    logger.info(f"结果缓存ID: {cache_id}")
    
    # 获取缓存的结果
    logger.info("获取缓存的结果")
    cached_result, meta = ResultCache.get_result(cache_id)
    print(f"分析类型: {meta['analysis_type']}")
    print(f"年龄平均值: {cached_result['summary']['mean']}")
    
    return cache_id

def demo_temp_file_manager():
    """演示临时文件管理功能"""
    logger.info("\n=== 临时文件管理示例 ===")
    
    # 创建临时文件
    logger.info("创建临时文本文件")
    text_file = TempFileManager.create_temp_file(
        prefix='demo_text_',
        suffix='.txt',
        content="这是一个示例临时文件内容\n包含多行文本\n用于演示临时文件管理功能"
    )
    logger.info(f"临时文本文件路径: {text_file}")
    
    # 创建临时二进制文件
    logger.info("创建临时二进制文件")
    binary_data = b'\x00\x01\x02\x03\x04\x05'
    binary_file = TempFileManager.create_temp_file(
        prefix='demo_binary_',
        suffix='.bin',
        content=binary_data,
        binary=True
    )
    logger.info(f"临时二进制文件路径: {binary_file}")
    
    # 创建临时目录
    logger.info("创建临时目录")
    temp_dir = TempFileManager.create_temp_dir(prefix='demo_dir_')
    logger.info(f"临时目录路径: {temp_dir}")
    
    # 在临时目录中创建文件
    with open(os.path.join(temp_dir, 'example.txt'), 'w') as f:
        f.write("临时目录中的文件")
    
    # 删除临时文件
    logger.info("删除临时文本文件")
    TempFileManager.delete_temp_file(text_file)
    
    return temp_dir

def demo_data_layer():
    """演示数据层集成功能"""
    logger.info("\n=== 数据层集成示例 ===")
    
    # 创建示例数据
    data = {
        'id': list(range(1, 101)),
        'date': pd.date_range(start='2023-01-01', periods=100).tolist(),
        'value': np.random.normal(100, 15, 100).tolist(),
        'category': np.random.choice(['A', 'B', 'C', 'D'], 100).tolist()
    }
    df = pd.DataFrame(data)
    
    # 使用数据层保存分析结果
    logger.info("使用数据层保存分析结果")
    
    # 模拟时间序列分析结果
    ts_result = {
        'model': 'ARIMA(1,1,1)',
        'parameters': {'p': 1, 'd': 1, 'q': 1},
        'metrics': {
            'rmse': 5.23,
            'mae': 4.12,
            'mape': 3.45
        },
        'forecast': df.tail(10).to_dict(orient='records')
    }
    
    # 保存结果
    result_info = DataLayer.save_analysis_result(
        result_data=ts_result,
        analysis_type='timeseries',
        parameters={'dataset_id': 'demo', 'model': 'ARIMA'},
        output_format='json'
    )
    
    logger.info(f"保存的结果信息: {result_info}")
    
    # 创建临时数据库
    logger.info("创建临时SQLite数据库")
    db_path, table = DataLayer.create_temp_db(df)
    logger.info(f"临时数据库路径: {db_path}, 表名: {table}")
    
    # 清理过期缓存和临时文件
    logger.info("清理过期缓存和临时文件")
    cleanup_result = DataLayer.cleanup()
    logger.info(f"清理结果: {cleanup_result}")

def main():
    """主函数"""
    logger.info("开始数据转换层示例演示")
    
    # 演示数据格式转换
    df = demo_data_conversion()
    
    # 演示数据集缓存
    dataset_id = demo_dataset_cache(df)
    
    # 演示结果缓存
    cache_id = demo_result_cache(df)
    
    # 演示临时文件管理
    temp_dir = demo_temp_file_manager()
    
    # 演示数据层集成功能
    demo_data_layer()
    
    logger.info("数据转换层示例演示完成")

if __name__ == "__main__":
    main() 