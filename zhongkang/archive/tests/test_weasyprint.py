#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import logging
from weasyprint import HTML, CSS
import tempfile

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('test_weasyprint')

def test_weasyprint():
    """测试WeasyPrint生成PDF功能"""
    
    logger.info("开始测试WeasyPrint生成PDF功能")
    
    # 创建一个简单的HTML内容
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>WeasyPrint测试</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; }
            h1 { color: #0066cc; }
            .container { border: 1px solid #ddd; padding: 20px; margin-top: 20px; }
        </style>
    </head>
    <body>
        <h1>WeasyPrint测试文档</h1>
        <p>这是一个测试WeasyPrint功能的文档。</p>
        <div class="container">
            <h2>测试内容</h2>
            <p>如果此PDF正确生成，则说明WeasyPrint工作正常。</p>
        </div>
    </body>
    </html>
    """
    
    try:
        # 创建临时目录
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_pdf:
            pdf_path = tmp_pdf.name
            logger.info(f"临时PDF文件路径: {pdf_path}")
        
        # 使用WeasyPrint生成PDF
        HTML(string=html_content).write_pdf(
            pdf_path,
            stylesheets=[
                CSS(string="""
                    @page { size: A4; margin: 1cm; }
                    body { font-family: Arial, sans-serif; }
                """)
            ]
        )
        
        # 检查文件是否生成及大小
        file_exists = os.path.exists(pdf_path)
        file_size = os.path.getsize(pdf_path) if file_exists else 0
        logger.info(f"PDF文件存在: {file_exists}, 大小: {file_size} 字节")
        
        if file_exists and file_size > 0:
            logger.info("WeasyPrint测试成功!")
        else:
            logger.error("WeasyPrint测试失败!")
            
        return file_exists and file_size > 0
    
    except Exception as e:
        logger.error(f"测试过程中发生错误: {str(e)}")
        return False
    finally:
        # 清理临时文件
        try:
            if 'pdf_path' in locals() and os.path.exists(pdf_path):
                os.unlink(pdf_path)
                logger.info(f"已清理临时PDF文件: {pdf_path}")
        except Exception as e:
            logger.error(f"清理临时文件失败: {str(e)}")

if __name__ == "__main__":
    success = test_weasyprint()
    print(f"测试结果: {'成功' if success else '失败'}") 