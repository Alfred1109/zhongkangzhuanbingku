#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt
import numpy as np
from base64 import b64encode
import tempfile
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('test_matplotlib')

def test_plot():
    """测试matplotlib绘图功能"""
    
    logger.info("开始测试matplotlib绘图功能")
    
    # 创建临时目录
    chart_dir = tempfile.mkdtemp()
    logger.info(f"创建临时目录: {chart_dir}")
    
    try:
        # 创建饼图
        logger.info("生成饼图...")
        fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
        labels = ['类别A', '类别B', '类别C', '类别D']
        values = [15, 30, 45, 10]
        colors = ['#dc3545', '#ffc107', '#17a2b8', '#28a745']
        
        ax.pie(values, labels=labels, autopct='%1.1f%%', startangle=90, colors=colors)
        ax.axis('equal')
        plt.title("测试饼图")
        
        pie_img_path = os.path.join(chart_dir, 'test_pie.png')
        plt.savefig(pie_img_path, bbox_inches='tight')
        plt.close()
        
        # 检查文件是否存在及大小
        file_exists = os.path.exists(pie_img_path)
        file_size = os.path.getsize(pie_img_path) if file_exists else 0
        logger.info(f"饼图文件存在: {file_exists}, 大小: {file_size} 字节")
        
        if file_exists and file_size > 0:
            logger.info("matplotlib绘图测试成功!")
        else:
            logger.error("matplotlib绘图测试失败!")
            
        return file_exists and file_size > 0
        
    except Exception as e:
        logger.error(f"测试过程中发生错误: {str(e)}")
        return False
    finally:
        # 清理临时目录
        import shutil
        try:
            shutil.rmtree(chart_dir)
            logger.info(f"已清理临时目录: {chart_dir}")
        except Exception as e:
            logger.error(f"清理临时目录失败: {str(e)}")

if __name__ == "__main__":
    success = test_plot()
    print(f"测试结果: {'成功' if success else '失败'}") 