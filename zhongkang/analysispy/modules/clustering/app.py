#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
聚类分析模块
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.express as px
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

def run_app():
    """运行聚类分析应用"""
    st.header("聚类分析")
    
    # 确保已经连接到数据库并选择了表
    if not st.session_state.db_connected or not st.session_state.current_table:
        st.warning("请先连接数据库并选择数据表")
        return
    
    # 获取当前选择的表数据
    table_name = st.session_state.current_table
    from analysispy.utils import db
    df = db.get_table_data(table_name)
    
    if df is None or df.empty:
        st.error(f"无法获取表 {table_name} 的数据")
        return
    
    # 创建左右布局
    left_col, right_col = st.columns([1, 2])
    
    # 左侧参数配置区域
    with left_col:
        st.subheader("参数设置")
        
        # 选择要用于聚类的特征
        numeric_columns = df.select_dtypes(include=['float', 'int']).columns.tolist()
        if not numeric_columns:
            st.error("未找到数值型列，无法进行聚类分析")
            return
        
        selected_features = st.multiselect(
            "选择用于聚类的特征",
            numeric_columns,
            default=numeric_columns[:min(5, len(numeric_columns))]
        )
        
        if not selected_features:
            st.error("请至少选择一个特征进行聚类分析")
            return
        
        # 选择聚类算法
        model_type = st.selectbox(
            "选择聚类算法",
            ["K均值聚类", "Mini-Batch K均值", "层次聚类", "DBSCAN"]
        )
        
        # 根据算法类型显示不同的参数设置
        if model_type in ["K均值聚类", "Mini-Batch K均值", "层次聚类"]:
            n_clusters = st.slider("聚类数量", min_value=2, max_value=10, value=3)
        else:  # DBSCAN
            n_clusters = None  # DBSCAN自动确定聚类数量
        
        # 数据预处理选项
        st.subheader("数据预处理")
        
        # 标准化数据
        standardize = st.checkbox("标准化数据", value=True, help="将特征标准化为均值为0，方差为1")
        
        # 执行聚类分析按钮
        if st.button("执行聚类分析"):
            # 准备数据
            X = df[selected_features].copy()
            
            # 处理缺失值
            if X.isnull().any().any():
                st.warning(f"数据中存在缺失值，将使用均值填充")
                X = X.fillna(X.mean())
            
            # 标准化数据
            if standardize:
                scaler = StandardScaler()
                X = pd.DataFrame(scaler.fit_transform(X), columns=X.columns)
            
            # 导入聚类分析函数
            from utils.clustering_analysis import perform_clustering
            
            # 运行聚类分析
            with st.spinner("聚类分析中..."):
                result = perform_clustering(
                    X, 
                    model_type, 
                    n_clusters, 
                    feature_names=X.columns.tolist(), 
                    random_state=42
                )
                
                # 将结果保存到session_state
                st.session_state.clustering_result = result
                st.session_state.clustering_params = {
                    'model_type': model_type,
                    'feature_names': X.columns.tolist()
                }
    
    # 右侧结果区域
    with right_col:
        # 数据预览
        st.subheader("数据预览")
        if table_name:
            preview_data = df.head(10)
            st.dataframe(preview_data, use_container_width=True)
        
        # 创建结果标签页
        result_tab1, result_tab2, result_tab3 = st.tabs(["结果", "图表", "报告"])
        
        # 检查是否有分析结果
        if 'clustering_result' in st.session_state:
            result = st.session_state.clustering_result
            params = st.session_state.clustering_params
            model_type = params['model_type']
            
            # 分析结果标签页
            with result_tab1:
                # 显示聚类评估指标
                st.subheader("聚类评估指标")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("轮廓系数", f"{result['silhouette_score']:.4f}")
                with col2:
                    if model_type in ['K均值聚类', 'Mini-Batch K均值']:
                        st.metric("惯性值 (越小越好)", f"{result['inertia']:.4f}")
                    else:
                        st.metric("Calinski-Harabasz指数", f"{result['calinski_harabasz_score']:.4f}")
                with col3:
                    st.metric("Davies-Bouldin指数 (越小越好)", f"{result['davies_bouldin_score']:.4f}")
                
                # 显示聚类结果数据表
                st.subheader("聚类结果数据")
                cluster_data = result['data_with_clusters'].copy()
                # 格式化聚类列为整数
                cluster_data['聚类'] = cluster_data['聚类'].astype(int)
                st.dataframe(cluster_data)
                
                # 提供下载聚类结果的功能
                st.download_button(
                    label="下载聚类结果",
                    data=cluster_data.to_csv(index=False).encode('utf-8'),
                    file_name='clustering_results.csv',
                    mime='text/csv',
                )
                
                # 显示每个簇的统计信息
                st.subheader("各簇统计信息")
                # 计算每个簇的大小
                cluster_sizes = cluster_data['聚类'].value_counts().sort_index()
                # 创建一个DataFrame来展示每个簇的大小和百分比
                cluster_summary = pd.DataFrame({
                    '簇号': cluster_sizes.index,
                    '样本数': cluster_sizes.values,
                    '百分比': (cluster_sizes.values / len(cluster_data) * 100).round(2)
                })
                st.dataframe(cluster_summary)
                
                # 显示每个簇的特征均值
                st.subheader("各簇特征均值")
                cluster_means = cluster_data.groupby('聚类').mean()
                st.dataframe(cluster_means.style.highlight_max(axis=0))
            
            # 分析图表标签页
            with result_tab2:
                # 显示降维可视化
                st.subheader("聚类结果可视化 (PCA降维)")
                
                # 使用plotly绘制散点图
                fig = px.scatter(
                    result['pca_result'], 
                    x='PCA1', 
                    y='PCA2', 
                    color='聚类',
                    color_continuous_scale=px.colors.qualitative.Bold,
                    title="PCA降维后的聚类结果可视化",
                    hover_data=['原始索引']
                )
                fig.update_layout(
                    xaxis_title="主成分1",
                    yaxis_title="主成分2",
                    legend_title="聚类",
                    coloraxis_colorbar=dict(title="聚类"),
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # 特征重要性或聚类中心
                st.subheader("特征分析")
                
                # 对于基于质心的模型，显示聚类中心
                if model_type in ['K均值聚类', 'Mini-Batch K均值']:
                    st.write("#### 聚类中心")
                    # 创建一个包含聚类中心的DataFrame
                    centers_df = pd.DataFrame(
                        result['cluster_centers'],
                        columns=result['feature_names']
                    )
                    # 添加簇标签
                    centers_df.index.name = '簇号'
                    centers_df.index = centers_df.index.map(lambda x: f'簇 {x}')
                    st.dataframe(centers_df.style.highlight_max(axis=1))
                    
                    # 使用条形图可视化聚类中心
                    st.write("#### 聚类中心可视化")
                    fig = px.imshow(
                        centers_df.values,
                        labels=dict(x="特征", y="聚类", color="数值"),
                        x=centers_df.columns,
                        y=centers_df.index,
                        color_continuous_scale='Viridis',
                        aspect="auto"
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                # 显示聚类特征分布
                st.subheader("各簇特征分布")
                # 选择要可视化的特征
                if len(result['feature_names']) > 10:
                    # 如果特征太多，只显示主要特征的分布
                    top_features = result['feature_names'][:10]
                    st.info(f"特征数量较多，仅显示前10个特征的分布情况。")
                else:
                    top_features = result['feature_names']
                
                # 为每个主要特征创建箱线图
                for feature in top_features:
                    fig = px.box(
                        result['data_with_clusters'], 
                        x='聚类', 
                        y=feature,
                        color='聚类',
                        title=f"各簇 {feature} 分布",
                        category_orders={"聚类": sorted(result['data_with_clusters']['聚类'].unique())}
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            # 分析报告标签页
            with result_tab3:
                st.subheader("聚类模型解释")
                
                # 提供更详细的模型解释
                st.write("### 模型概述")
                
                if model_type == "K均值聚类":
                    st.write("""
                    **K均值聚类**是一种迭代聚类算法，将数据点分配到最近的聚类中心，然后重新计算中心点，直到收敛。
                    
                    主要特点：
                    - 算法简单高效，适合大型数据集
                    - 假设聚类具有球形结构和相似大小
                    - 对异常值敏感
                    - 需要预先指定聚类数量
                    """)
                elif model_type == "Mini-Batch K均值":
                    st.write("""
                    **Mini-Batch K均值**是K均值的变体，使用小批量数据进行迭代，减少计算量。
                    
                    主要特点：
                    - 计算效率高，适合超大型数据集
                    - 内存占用低
                    - 结果质量略低于标准K均值
                    - 通常收敛更快
                    """)
                elif model_type == "层次聚类":
                    st.write("""
                    **层次聚类**构建聚类的嵌套层次结构，可以自底向上(凝聚法)或自顶向下(分裂法)进行。
                    
                    主要特点：
                    - 无需预先指定聚类数量
                    - 可以创建聚类的层次树状图
                    - 计算复杂度高，不适合大型数据集
                    - 能够捕捉复杂的聚类结构
                    """)
                elif model_type == "DBSCAN":
                    st.write("""
                    **DBSCAN**（基于密度的空间聚类）通过识别高密度区域作为聚类中心，并将周围密度可达的点归为一类。
                    
                    主要特点：
                    - 无需预先指定聚类数量
                    - 能够识别任意形状的聚类
                    - 对噪声和异常值鲁棒
                    - 能自动检测噪声点
                    - 不擅长处理变密度聚类
                    """)
                
                # 评估解读
                st.write("### 聚类评估解读")
                
                silhouette = result['silhouette_score']
                if silhouette > 0.7:
                    st.success(f"轮廓系数为{silhouette:.4f}，表明聚类结构非常明确，各簇之间分离得很好。")
                elif silhouette > 0.5:
                    st.success(f"轮廓系数为{silhouette:.4f}，表明聚类结构合理，各簇有较好的分离。")
                elif silhouette > 0.3:
                    st.info(f"轮廓系数为{silhouette:.4f}，表明聚类结构基本合理，但各簇之间可能有一定重叠。")
                else:
                    st.warning(f"轮廓系数为{silhouette:.4f}，表明聚类结构不太明确，各簇之间重叠较多。")
                
                # 聚类结果解读
                st.write("### 聚类结果解读")
                
                # 计算特征在各簇的相对重要性
                cluster_means = result['data_with_clusters'].groupby('聚类').mean()
                # 计算每个簇相对于整体均值的差异
                overall_mean = result['data_with_clusters'].drop('聚类', axis=1).mean()
                relative_importance = cluster_means.subtract(overall_mean)
                # 找出每个簇的显著特征（相对值较大的特征）
                
                for cluster in sorted(result['data_with_clusters']['聚类'].unique()):
                    st.write(f"#### 簇 {cluster} 特点")
                    
                    # 获取该簇的样本数和百分比
                    cluster_size = (result['data_with_clusters']['聚类'] == cluster).sum()
                    cluster_percent = cluster_size / len(result['data_with_clusters']) * 100
                    
                    st.write(f"该簇包含 {cluster_size} 个样本，占总体的 {cluster_percent:.2f}%")
                    
                    # 找出该簇中值显著高于平均的特征（正向特征）
                    cluster_profile = relative_importance.loc[cluster].sort_values(ascending=False)
                    top_positive = cluster_profile.head(3)
                    top_negative = cluster_profile.tail(3)
                    
                    if not top_positive.empty:
                        st.write("显著高于平均的特征:")
                        for feature, value in top_positive.items():
                            if value > 0:
                                st.write(f"- {feature}: 高出平均值 {value:.4f}")
                    
                    if not top_negative.empty:
                        st.write("显著低于平均的特征:")
                        for feature, value in top_negative.items():
                            if value < 0:
                                st.write(f"- {feature}: 低于平均值 {abs(value):.4f}")
                
                # 提供改进建议
                st.write("### 改进建议")
                
                st.write("""
                - 特征工程: 考虑添加新特征或转换现有特征以更好地区分簇
                - 聚类数量: 尝试不同的聚类数量并比较结果
                - 特征选择: 移除噪声特征或高度相关的特征
                - 数据预处理: 确保特征已正确标准化/归一化
                - 尝试其他聚类算法: 不同算法可能更适合您的数据结构
                """)
        else:
            # 初始状态，显示提示信息
            with result_tab1:
                st.info("请在左侧配置参数并执行分析")
            with result_tab2:
                st.info("分析图表将显示在这里")
            with result_tab3:
                st.info("分析报告将显示在这里") 