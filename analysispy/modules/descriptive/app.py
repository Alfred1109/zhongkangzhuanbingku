#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
描述性统计分析模块
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
import sys
import os
import io
import json
import tempfile
import time
import logging
from flask import Blueprint, request, jsonify, send_file
from scipy import stats

# 修改导入语句
from analysispy.utils import db, visualization

def run_app():
    """运行描述性统计分析应用"""
    st.header("描述性统计分析")
    
    # 确保已经连接到数据库并选择了表
    if not st.session_state.db_connected or not st.session_state.current_table:
        st.warning("请先连接数据库并选择数据表")
        return
    
    # 获取当前选择的表数据
    table_name = st.session_state.current_table
    df = db.get_table_data(table_name)
    
    if df is None or df.empty:
        st.error(f"无法获取表 {table_name} 的数据")
        return
    
    # 创建左右布局
    left_col, right_col = st.columns([1, 2])
    
    # 获取数值列和类别列
    num_columns = df.select_dtypes(include=['float', 'int']).columns.tolist()
    cat_columns = df.select_dtypes(include=['object', 'category']).columns.tolist()
    
    # 左侧参数配置区域
    with left_col:
        st.subheader("参数配置")
        
        # 选择要分析的数值列
        if num_columns:
            selected_num_cols = st.multiselect("选择要分析的数值列", num_columns, default=num_columns[:min(5, len(num_columns))])
        else:
            selected_num_cols = []
            st.info("该数据集没有数值列可分析")
        
        # 选择要分析的类别列
        if cat_columns:
            selected_cat_cols = st.multiselect("选择要分析的类别列", cat_columns, default=cat_columns[:min(3, len(cat_columns))])
        else:
            selected_cat_cols = []
            st.info("该数据集没有类别列可分析")
        
        # 选择相关系数计算方法
        if len(num_columns) >= 2:
            corr_method = st.radio("相关系数计算方法", ["Pearson", "Spearman", "Kendall"], horizontal=True)
        
        # 添加执行按钮
        if st.button("运行描述性统计分析"):
            # 计算相关矩阵
            if len(selected_num_cols) >= 2:
                corr_matrix = df[selected_num_cols].corr(method=corr_method.lower())
                
                # 找出高相关性的变量对
                high_corr = []
                for i in range(len(selected_num_cols)):
                    for j in range(i+1, len(selected_num_cols)):
                        corr_val = corr_matrix.iloc[i, j]
                        if abs(corr_val) >= 0.7:  # 强相关性阈值
                            high_corr.append((selected_num_cols[i], selected_num_cols[j], corr_val))
            else:
                corr_matrix = None
                high_corr = []
            
            # 将分析结果存储到session_state
            st.session_state.descriptive_analysis = {
                'selected_num_cols': selected_num_cols,
                'selected_cat_cols': selected_cat_cols,
                'corr_method': corr_method if len(num_columns) >= 2 else None,
                'corr_matrix': corr_matrix,
                'high_corr': high_corr
            }
    
    # 右侧结果区域
    with right_col:
        # 数据预览
        st.subheader("数据预览")
        st.dataframe(df.head(10))
        
        # 显示基本数据信息
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"行数: {df.shape[0]}")
            st.write(f"列数: {df.shape[1]}")
        with col2:
            st.write(f"数值型列: {len(df.select_dtypes(include=['float', 'int']).columns)}")
            st.write(f"类别型列: {len(df.select_dtypes(include=['object', 'category']).columns)}")
        
        # 创建主要标签页
        tab1, tab2, tab3 = st.tabs(["结果", "图表", "报告"])
        
        # 检查是否有分析结果
        if 'descriptive_analysis' in st.session_state:
            analysis = st.session_state.descriptive_analysis
            selected_num_cols = analysis['selected_num_cols']
            selected_cat_cols = analysis['selected_cat_cols']
            corr_method = analysis['corr_method']
            corr_matrix = analysis['corr_matrix']
            high_corr = analysis['high_corr']
            
            if selected_num_cols or selected_cat_cols:
                # 1. 结果标签页 - 放置统计数据和表格
                with tab1:
                    # 显示数据类型
                    st.subheader("数据类型")
                    dtypes_df = pd.DataFrame({
                        '列名': df.dtypes.index,
                        '数据类型': df.dtypes.values.astype(str),
                        '非空值数量': df.count().values,
                        '空值数量': df.isnull().sum().values,
                        '空值比例': (df.isnull().sum().values / len(df) * 100).round(2),
                        '唯一值数量': [df[col].nunique() for col in df.columns]
                    })
                    st.dataframe(dtypes_df)
                    
                    # 显示数据缺失情况
                    st.subheader("数据缺失情况")
                    if df.isnull().sum().sum() > 0:
                        # 计算每列的缺失值百分比
                        missing_percent = (df.isnull().sum() / len(df) * 100).reset_index()
                        missing_percent.columns = ['列名', '缺失比例']
                        missing_percent = missing_percent[missing_percent['缺失比例'] > 0].sort_values('缺失比例', ascending=False)
                        
                        if not missing_percent.empty:
                            st.dataframe(missing_percent)
                    else:
                        st.info("数据集没有缺失值")
                        
                    # 数值列统计摘要
                    if selected_num_cols:
                        st.subheader("数值统计摘要")
                        
                        # 计算并显示统计摘要
                        summary_df = df[selected_num_cols].describe().T
                        summary_df['方差'] = df[selected_num_cols].var()
                        summary_df['偏度'] = df[selected_num_cols].skew()
                        summary_df['峰度'] = df[selected_num_cols].kurt()
                        
                        # 重命名列以便显示中文
                        summary_df.columns = ['计数', '均值', '标准差', '最小值', '25%分位数', '中位数', '75%分位数', '最大值', '方差', '偏度', '峰度']
                        st.dataframe(summary_df)
                    
                    # 类别列统计摘要
                    if selected_cat_cols:
                        st.subheader("类别统计摘要")
                        
                        for col in selected_cat_cols:
                            st.write(f"**{col}** 类别统计:")
                            
                            # 计算类别频率和百分比
                            cat_counts = df[col].value_counts().reset_index()
                            cat_counts.columns = ['类别', '频次']
                            cat_counts['百分比'] = (cat_counts['频次'] / cat_counts['频次'].sum() * 100).round(2)
                            
                            # 显示统计表
                            st.dataframe(cat_counts)
                    
                    # 相关性分析结果
                    if len(selected_num_cols) >= 2 and corr_matrix is not None:
                        st.subheader("相关性分析结果")
                        
                        # 显示相关矩阵
                        st.write(f"{corr_method} 相关系数矩阵:")
                        st.dataframe(corr_matrix.style.background_gradient(cmap='coolwarm', axis=None, vmin=-1, vmax=1))
                        
                        # 显示高相关性的变量对
                        if high_corr:
                            st.subheader("强相关变量对")
                            for var1, var2, corr in high_corr:
                                st.write(f"**{var1}** 和 **{var2}**: {corr:.4f} ({'正相关' if corr > 0 else '负相关'})")
                
                # 2. 图表标签页 - 放置可视化图表
                with tab2:
                    # 显示数据缺失情况可视化
                    if df.isnull().sum().sum() > 0:
                        st.subheader("数据缺失情况")
                        # 计算每列的缺失值百分比
                        missing_percent = (df.isnull().sum() / len(df) * 100).reset_index()
                        missing_percent.columns = ['列名', '缺失比例']
                        missing_percent = missing_percent[missing_percent['缺失比例'] > 0].sort_values('缺失比例', ascending=False)
                        
                        if not missing_percent.empty:
                            fig = px.bar(
                                missing_percent, 
                                x='列名', 
                                y='缺失比例',
                                title='各列缺失值比例',
                                text_auto='.2f',
                                color='缺失比例',
                                color_continuous_scale='Reds'
                            )
                            fig.update_layout(height=400, width=700)
                            st.plotly_chart(fig)
                    
                    # 为数值列创建箱线图
                    if selected_num_cols:
                        st.subheader("箱线图")
                        fig = go.Figure()
                        for col in selected_num_cols:
                            fig.add_trace(go.Box(y=df[col], name=col))
                        fig.update_layout(height=500, width=800)
                        st.plotly_chart(fig)
                    
                    # 为类别列创建条形图
                    if selected_cat_cols:
                        st.subheader("类别分布图")
                        for col in selected_cat_cols:
                            cat_counts = df[col].value_counts().reset_index()
                            cat_counts.columns = ['类别', '频次']
                            
                            fig = px.bar(
                                cat_counts, 
                                x='类别', 
                                y='频次', 
                                title=f'{col} 类别分布',
                                text='频次',
                                color='频次',
                                color_continuous_scale='Blues'
                            )
                            st.plotly_chart(fig)
                
                # 3. 报告标签页 - 放置分析报告
                with tab3:
                    st.subheader("描述性统计分析报告")
                    
                    st.markdown("""
                    ## 描述性统计分析报告
                    
                    ### 分析概述
                    描述性统计分析是对数据进行汇总和描述，帮助理解数据的基本特征、分布和关系。
                    
                    ### 数据基本信息
                    """)
                    
                    st.write(f"- 数据集名称: {table_name}")
                    st.write(f"- 样本量: {df.shape[0]} 行")
                    st.write(f"- 变量数: {df.shape[1]} 列")
                    st.write(f"- 数值型变量: {len(num_columns)} 列")
                    st.write(f"- 类别型变量: {len(cat_columns)} 列")
                    
                    if df.isnull().sum().sum() > 0:
                        st.write(f"- 存在缺失值: 是 ({df.isnull().sum().sum()} 个)")
                    else:
                        st.write("- 存在缺失值: 否")
                    
                    if selected_num_cols:
                        st.markdown("### 数值变量分析结果")
                        
                        for col in selected_num_cols:
                            st.write(f"**{col}**:")
                            mean_val = df[col].mean()
                            median_val = df[col].median()
                            std_val = df[col].std()
                            min_val = df[col].min()
                            max_val = df[col].max()
                            skew_val = df[col].skew()
                            
                            st.write(f"- 均值: {mean_val:.4f}")
                            st.write(f"- 中位数: {median_val:.4f}")
                            st.write(f"- 标准差: {std_val:.4f}")
                            st.write(f"- 范围: {min_val:.4f} - {max_val:.4f}")
                            
                            # 分布特征解释
                            if abs(skew_val) < 0.5:
                                st.write(f"- 分布特征: 近似对称 (偏度 = {skew_val:.4f})")
                            elif skew_val > 0.5:
                                st.write(f"- 分布特征: 右偏 (偏度 = {skew_val:.4f})")
                            else:
                                st.write(f"- 分布特征: 左偏 (偏度 = {skew_val:.4f})")
                    
                    if len(selected_num_cols) >= 2 and high_corr:
                        st.markdown("### 相关性分析结果")
                        
                        st.write("**强相关变量对** (|r| >= 0.7):")
                        for var1, var2, corr in high_corr:
                            st.write(f"- {var1} 与 {var2}: {corr:.4f} ({'正相关' if corr > 0 else '负相关'})")
                    elif len(selected_num_cols) >= 2:
                        st.write("所选变量之间没有强相关关系 (|r| >= 0.7)")
            else:
                # 如果没有选择任何列，显示提示信息
                with tab1:
                    st.info("请在左侧选择要分析的列")
                with tab2:
                    st.info("请在左侧选择要分析的列")
                with tab3:
                    st.info("请在左侧选择要分析的列")
        else:
            # 如果还没有运行分析，显示提示信息
            with tab1:
                st.info("请在左侧配置参数并执行分析")
            with tab2:
                st.info("请在左侧配置参数并执行分析")
            with tab3:
                st.info("请在左侧配置参数并执行分析") 