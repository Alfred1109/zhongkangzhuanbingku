#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
数据分析平台主应用程序
"""

import os
import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime

# 导入自定义模块
from utils import db, visualization, report

# 导入各功能模块
from modules.descriptive import app as descriptive_app
from modules.regression import app as regression_app
from modules.hypothesis import app as hypothesis_app
from modules.survival import app as survival_app
from modules.causal import app as causal_app
from modules.network import app as network_app
from modules.time_series import app as time_series_app
from modules.clustering import app as clustering_app

# 设置页面配置
st.set_page_config(
    page_title="数据分析平台",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 20px;
        border-radius: 4px 4px 0 0;
    }
    h1, h2, h3, h4 {
        margin-top: 0.5rem !important;
        margin-bottom: 1rem !important;
    }
    .stDataFrame {
        max-height: 400px;
        overflow: auto;
    }
</style>
""", unsafe_allow_html=True)

# 创建示例数据库目录
os.makedirs('data/db', exist_ok=True)


# 状态管理函数
def init_session_state():
    """初始化会话状态变量"""
    if 'db_connected' not in st.session_state:
        st.session_state.db_connected = False
    
    if 'current_table' not in st.session_state:
        st.session_state.current_table = None
    
    if 'tables_info' not in st.session_state:
        st.session_state.tables_info = []


# 数据库连接函数
def connect_database(db_path):
    """连接到SQLite数据库"""
    success = db.connect_db(db_path)
    if success:
        st.session_state.db_connected = True
        st.session_state.tables_info = db.get_tables_info()
        if len(st.session_state.tables_info) > 0:
            st.session_state.current_table = st.session_state.tables_info[0]['name']
    else:
        st.session_state.db_connected = False
    
    return success


# 断开数据库连接函数
def disconnect_database():
    """断开数据库连接"""
    db.disconnect_db()
    st.session_state.db_connected = False
    st.session_state.current_table = None
    st.session_state.tables_info = []


# 侧边栏函数
def render_sidebar():
    """渲染侧边栏"""
    with st.sidebar:
        st.title("数据分析平台")
        
        # 数据库连接区域
        st.header("数据库连接")
        
        if not st.session_state.db_connected:
            # 选择连接方式
            conn_type = st.radio(
                "选择连接方式：",
                ["连接现有数据库", "创建示例数据库"],
                horizontal=True
            )
            
            if conn_type == "连接现有数据库":
                # 上传SQLite数据库文件
                uploaded_file = st.file_uploader("上传SQLite数据库", type=["db", "sqlite", "sqlite3"])
                
                if uploaded_file is not None:
                    # 保存上传的文件
                    db_path = f"data/db/{uploaded_file.name}"
                    with open(db_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    
                    # 连接数据库
                    if connect_database(db_path):
                        st.success(f"成功连接到数据库: {uploaded_file.name}")
                    else:
                        st.error("数据库连接失败，请检查文件格式")
                
                # 或选择现有数据库文件
                st.write("或选择现有数据库文件：")
                db_files = [f for f in os.listdir('data/db') if f.endswith(('.db', '.sqlite', '.sqlite3'))]
                
                if db_files:
                    selected_db = st.selectbox("选择数据库文件", db_files)
                    if st.button("连接"):
                        db_path = f"data/db/{selected_db}"
                        if connect_database(db_path):
                            st.success(f"成功连接到数据库: {selected_db}")
                        else:
                            st.error("数据库连接失败")
                else:
                    st.info("没有找到现有数据库文件")
            
            else:  # 创建示例数据库
                st.write("将创建一个包含多种数据集的示例数据库用于测试。")
                if st.button("创建示例数据库"):
                    with st.spinner("正在创建示例数据库..."):
                        # 执行脚本创建示例数据
                        import subprocess
                        try:
                            result = subprocess.run(
                                ["python", "data/create_sample_db.py"],
                                capture_output=True,
                                text=True,
                                check=True
                            )
                            st.success("示例数据库创建成功！")
                            # 连接新创建的示例数据库
                            if connect_database("data/db/sample_data.db"):
                                st.success("已连接到示例数据库")
                            else:
                                st.error("连接示例数据库失败")
                        except subprocess.CalledProcessError as e:
                            st.error(f"创建示例数据库失败: {e.stderr}")
        
        else:  # 已连接数据库
            st.success("数据库已连接")
            
            # 显示数据库信息
            tables_count = len(st.session_state.tables_info)
            st.write(f"包含 {tables_count} 个数据表")
            
            # 表格选择下拉框
            table_names = [table['name'] for table in st.session_state.tables_info]
            selected_table = st.selectbox("选择数据表", table_names)
            
            # 更新当前选择的表
            if selected_table != st.session_state.current_table:
                st.session_state.current_table = selected_table
                # 这里可以添加表更改时的回调逻辑
            
            # 表格详细信息
            for table in st.session_state.tables_info:
                if table['name'] == selected_table:
                    st.write(f"行数: {table['rows']}")
                    st.write(f"列数: {table['columns']}")
                    break
            
            # 断开连接按钮
            if st.button("断开连接"):
                disconnect_database()
                st.experimental_rerun()
        
        # 添加一条分隔线
        st.markdown("---")
        
        # 页面底部信息
        st.caption("© 2023 数据分析平台")


# 页面内容区域
def render_main_area():
    """渲染主要内容区域"""
    if not st.session_state.db_connected:
        # 未连接数据库时显示欢迎页面
        st.title("欢迎使用数据分析平台")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("""
            **数据分析平台**是一个强大的分析工具，可帮助您：
            
            * 从SQLite数据库获取数据
            * 执行各种统计分析和机器学习模型
            * 生成可视化图表和分析报告
            
            请使用左侧面板连接数据库以开始分析。
            """)
        
        with col2:
            st.info("支持的分析类型：")
            st.markdown("""
            * 描述和统计分析
            * 假设检验
            * 生存分析
            * 回归和分类
            * 因果推断
            * 网络分析
            """)
        
        # 展示一些平台功能的预览图片
        st.markdown("---")
        st.subheader("平台功能预览")
        
        # 这里可以添加一些示例图片展示
    
    else:
        # 已连接数据库，显示主界面
        
        # 创建八个标签页
        tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
            "描述和统计分析", "假设检验", "生存分析", 
            "回归和分类", "因果推断", "网络分析",
            "时间序列分析", "聚类分析"
        ])
        
        # 调用相应模块的run_app函数
        with tab1:
            descriptive_app.run_app()
        
        # 其他标签页类似，后续会替换为实际功能
        with tab2:
            hypothesis_app.run_app()
        
        with tab3:
            survival_app.run_app()
        
        with tab4:
            regression_app.run_app()
        
        with tab5:
            causal_app.run_app()
        
        with tab6:
            network_app.run_app()
        
        with tab7:
            time_series_app.run_app()
        
        with tab8:
            clustering_app.run_app()
    
# 主函数入口点
def main():
    """应用程序主函数"""
    # 初始化会话状态
    init_session_state()
    
    # 渲染侧边栏
    render_sidebar()
    
    # 渲染主内容区域
    render_main_area()


if __name__ == "__main__":
    main()