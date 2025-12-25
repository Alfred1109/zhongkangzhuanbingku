#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
聚类分析工具模块
提供各种聚类算法的实现和评估功能
"""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans, MiniBatchKMeans, AgglomerativeClustering, DBSCAN, SpectralClustering
from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score
from sklearn.decomposition import PCA
import matplotlib.pyplot as plt

def perform_clustering(data, model_type, n_clusters=None, feature_names=None, random_state=42):
    """
    执行聚类分析
    
    参数:
    ----
    data : DataFrame 或 ndarray
        用于聚类的数据
    model_type : str
        聚类算法类型，可选值: 'K均值聚类', 'Mini-Batch K均值', '层次聚类', 'DBSCAN'
    n_clusters : int, 可选
        聚类数量，对于DBSCAN不需要
    feature_names : list, 可选
        特征名称列表
    random_state : int, 可选
        随机种子，用于可重复性
        
    返回:
    ----
    dict
        包含聚类结果和评估指标的字典
    """
    # 确保数据是numpy数组
    if isinstance(data, pd.DataFrame):
        X = data.values
        if feature_names is None:
            feature_names = data.columns.tolist()
    else:
        X = data
        if feature_names is None:
            feature_names = [f'特征{i+1}' for i in range(X.shape[1])]
    
    # 初始化结果字典
    result = {
        'feature_names': feature_names,
        'model_type': model_type
    }
    
    # 根据选择的算法执行聚类
    if model_type == "K均值聚类":
        model = KMeans(n_clusters=n_clusters, random_state=random_state)
        result['model'] = model
        labels = model.fit_predict(X)
        result['cluster_centers'] = model.cluster_centers_
        result['inertia'] = model.inertia_
        
    elif model_type == "Mini-Batch K均值":
        model = MiniBatchKMeans(n_clusters=n_clusters, random_state=random_state)
        result['model'] = model
        labels = model.fit_predict(X)
        result['cluster_centers'] = model.cluster_centers_
        result['inertia'] = model.inertia_
        
    elif model_type == "层次聚类":
        model = AgglomerativeClustering(n_clusters=n_clusters)
        result['model'] = model
        labels = model.fit_predict(X)
        # 层次聚类没有簇中心，但我们可以计算每个簇的均值作为簇中心
        centers = np.zeros((n_clusters, X.shape[1]))
        for i in range(n_clusters):
            mask = (labels == i)
            if np.any(mask):
                centers[i] = X[mask].mean(axis=0)
        result['cluster_centers'] = centers
        
    elif model_type == "DBSCAN":
        # DBSCAN参数可以根据需要调整
        model = DBSCAN(eps=0.5, min_samples=5)
        result['model'] = model
        labels = model.fit_predict(X)
        
        # 将-1标签（噪声点）重新标记为最大簇号+1
        if -1 in labels:
            max_label = labels.max()
            labels[labels == -1] = max_label + 1
        
        # 计算每个簇的中心
        unique_labels = np.unique(labels)
        centers = np.zeros((len(unique_labels), X.shape[1]))
        for i, label in enumerate(unique_labels):
            mask = (labels == label)
            if np.any(mask):
                centers[i] = X[mask].mean(axis=0)
        result['cluster_centers'] = centers
    
    # 计算评估指标
    if len(np.unique(labels)) > 1:  # 确保至少有两个簇
        result['silhouette_score'] = silhouette_score(X, labels)
        result['davies_bouldin_score'] = davies_bouldin_score(X, labels)
        result['calinski_harabasz_score'] = calinski_harabasz_score(X, labels)
    else:
        result['silhouette_score'] = 0
        result['davies_bouldin_score'] = 0
        result['calinski_harabasz_score'] = 0
    
    # 创建带有聚类标签的数据
    if isinstance(data, pd.DataFrame):
        result_df = data.copy()
    else:
        result_df = pd.DataFrame(X, columns=feature_names)
    
    result_df['聚类'] = labels
    result['data_with_clusters'] = result_df
    
    # 使用PCA降维以便可视化
    if X.shape[1] > 2:
        pca = PCA(n_components=2)
        pca_result = pca.fit_transform(X)
        pca_df = pd.DataFrame({
            'PCA1': pca_result[:, 0],
            'PCA2': pca_result[:, 1],
            '聚类': labels,
            '原始索引': np.arange(len(X))
        })
        result['pca_result'] = pca_df
        result['pca_explained_variance'] = pca.explained_variance_ratio_
    else:
        # 如果特征数量小于等于2，不需要降维
        pca_df = pd.DataFrame({
            'PCA1': X[:, 0],
            'PCA2': X[:, 1] if X.shape[1] > 1 else np.zeros(X.shape[0]),
            '聚类': labels,
            '原始索引': np.arange(len(X))
        })
        result['pca_result'] = pca_df
        result['pca_explained_variance'] = [1.0, 0.0] if X.shape[1] > 1 else [1.0]
    
    return result 

def clustering_analysis(df, algorithm, **kwargs):
    """
    执行聚类分析并返回API友好的结果格式
    
    参数:
    ----
    df : DataFrame
        用于聚类的数据框
    algorithm : str
        聚类算法，可选值: 'K-Means', 'DBSCAN', '层次聚类', '谱聚类'
    **kwargs : 
        算法特定参数
        - K-Means: n_clusters (默认3)
        - DBSCAN: eps (默认0.5), min_samples (默认5)
        - 层次聚类: n_clusters (默认3), linkage (默认'ward')
        - 谱聚类: n_clusters (默认3), affinity (默认'rbf')
        
    返回:
    ----
    dict
        包含聚类结果的字典
    """
    # 参数处理
    n_clusters = kwargs.get('n_clusters', 3)
    
    # 确保数据是浮点型
    X = df.astype(float)
    
    # 选择并执行聚类算法
    if algorithm == 'K-Means':
        model = KMeans(n_clusters=n_clusters, random_state=42)
        labels = model.fit_predict(X)
        
        # 获取簇中心
        centers = model.cluster_centers_
        
        # 计算每个簇的样本数
        unique_labels, counts = np.unique(labels, return_counts=True)
        cluster_sizes = {int(label): int(count) for label, count in zip(unique_labels, counts)}
        
        # 计算特征重要性（使用簇中心与全局平均值的差异）
        feature_importance = {}
        global_mean = X.mean().values
        for i, feature in enumerate(X.columns):
            importance = np.abs(centers[:, i] - global_mean[i]).mean()
            feature_importance[feature] = float(importance)
        
        # 获取每个簇的代表性样本（最接近簇中心的样本）
        cluster_samples = {}
        for label in unique_labels:
            mask = (labels == label)
            cluster_points = X[mask].values
            center = centers[label]
            
            # 计算到中心的距离
            distances = np.sqrt(((cluster_points - center) ** 2).sum(axis=1))
            closest_idx = np.argsort(distances)[:min(5, len(distances))]
            
            # 获取原始索引
            original_indices = np.where(mask)[0][closest_idx]
            
            # 保存代表性样本
            cluster_samples[int(label)] = original_indices.tolist()
        
        # 计算轮廓系数
        sil_score = silhouette_score(X, labels) if len(unique_labels) > 1 else 0
        
        return {
            'n_clusters': len(unique_labels),
            'cluster_sizes': cluster_sizes,
            'silhouette_score': sil_score,
            'feature_importance': feature_importance,
            'cluster_centers': centers.tolist(),
            'cluster_samples': cluster_samples,
            'inertia': float(model.inertia_)
        }
        
    elif algorithm == 'DBSCAN':
        eps = kwargs.get('eps', 0.5)
        min_samples = kwargs.get('min_samples', 5)
        
        model = DBSCAN(eps=eps, min_samples=min_samples)
        labels = model.fit_predict(X)
        
        # 计算每个簇的样本数
        unique_labels = np.unique(labels)
        counts = np.array([np.sum(labels == label) for label in unique_labels])
        cluster_sizes = {int(label): int(count) for label, count in zip(unique_labels, counts)}
        
        # 计算簇中心
        centers = []
        for label in unique_labels:
            if label != -1:  # 忽略噪声点
                mask = (labels == label)
                center = X[mask].mean().values
                centers.append(center)
        
        # 如果有噪声点，添加噪声点的"中心"
        if -1 in unique_labels:
            noise_mask = (labels == -1)
            if np.any(noise_mask):
                noise_center = X[noise_mask].mean().values
                centers.append(noise_center)
        
        centers = np.array(centers)
        
        # 计算特征重要性
        feature_importance = {}
        if len(centers) > 0:
            global_mean = X.mean().values
            for i, feature in enumerate(X.columns):
                importance = np.abs(centers[:, i] - global_mean[i]).mean()
                feature_importance[feature] = float(importance)
        else:
            for feature in X.columns:
                feature_importance[feature] = 0.0
        
        # 获取每个簇的代表性样本
        cluster_samples = {}
        for label in unique_labels:
            if label == -1:
                continue  # 跳过噪声点
                
            mask = (labels == label)
            cluster_points = X[mask].values
            center_idx = np.where(unique_labels == label)[0][0]
            if center_idx < len(centers):
                center = centers[center_idx]
                
                # 计算到中心的距离
                distances = np.sqrt(((cluster_points - center) ** 2).sum(axis=1))
                closest_idx = np.argsort(distances)[:min(5, len(distances))]
                
                # 获取原始索引
                original_indices = np.where(mask)[0][closest_idx]
                
                # 保存代表性样本
                cluster_samples[int(label)] = original_indices.tolist()
        
        # 计算轮廓系数（如果有多个有效簇）
        valid_labels = labels[labels != -1]
        if len(np.unique(valid_labels)) > 1 and len(valid_labels) > 1:
            X_valid = X.iloc[labels != -1]
            sil_score = silhouette_score(X_valid, valid_labels)
        else:
            sil_score = 0
        
        return {
            'n_clusters': len(unique_labels) - (1 if -1 in unique_labels else 0),
            'cluster_sizes': cluster_sizes,
            'silhouette_score': sil_score,
            'feature_importance': feature_importance,
            'cluster_centers': centers.tolist() if len(centers) > 0 else [],
            'cluster_samples': cluster_samples,
            'n_noise': int(np.sum(labels == -1))
        }
        
    elif algorithm == '层次聚类':
        linkage = kwargs.get('linkage', 'ward')
        
        model = AgglomerativeClustering(n_clusters=n_clusters, linkage=linkage)
        labels = model.fit_predict(X)
        
        # 计算每个簇的样本数
        unique_labels, counts = np.unique(labels, return_counts=True)
        cluster_sizes = {int(label): int(count) for label, count in zip(unique_labels, counts)}
        
        # 计算簇中心
        centers = np.zeros((n_clusters, X.shape[1]))
        for i in range(n_clusters):
            mask = (labels == i)
            if np.any(mask):
                centers[i] = X[mask].mean().values
        
        # 计算特征重要性
        feature_importance = {}
        global_mean = X.mean().values
        for i, feature in enumerate(X.columns):
            importance = np.abs(centers[:, i] - global_mean[i]).mean()
            feature_importance[feature] = float(importance)
        
        # 获取每个簇的代表性样本
        cluster_samples = {}
        for label in unique_labels:
            mask = (labels == label)
            cluster_points = X[mask].values
            center = centers[label]
            
            # 计算到中心的距离
            distances = np.sqrt(((cluster_points - center) ** 2).sum(axis=1))
            closest_idx = np.argsort(distances)[:min(5, len(distances))]
            
            # 获取原始索引
            original_indices = np.where(mask)[0][closest_idx]
            
            # 保存代表性样本
            cluster_samples[int(label)] = original_indices.tolist()
        
        # 计算轮廓系数
        sil_score = silhouette_score(X, labels) if len(unique_labels) > 1 else 0
        
        return {
            'n_clusters': n_clusters,
            'cluster_sizes': cluster_sizes,
            'silhouette_score': sil_score,
            'feature_importance': feature_importance,
            'cluster_centers': centers.tolist(),
            'cluster_samples': cluster_samples
        }
        
    elif algorithm == '谱聚类':
        affinity = kwargs.get('affinity', 'rbf')
        
        model = SpectralClustering(n_clusters=n_clusters, affinity=affinity, random_state=42)
        labels = model.fit_predict(X)
        
        # 计算每个簇的样本数
        unique_labels, counts = np.unique(labels, return_counts=True)
        cluster_sizes = {int(label): int(count) for label, count in zip(unique_labels, counts)}
        
        # 计算簇中心
        centers = np.zeros((n_clusters, X.shape[1]))
        for i in range(n_clusters):
            mask = (labels == i)
            if np.any(mask):
                centers[i] = X[mask].mean().values
        
        # 计算特征重要性
        feature_importance = {}
        global_mean = X.mean().values
        for i, feature in enumerate(X.columns):
            importance = np.abs(centers[:, i] - global_mean[i]).mean()
            feature_importance[feature] = float(importance)
        
        # 获取每个簇的代表性样本
        cluster_samples = {}
        for label in unique_labels:
            mask = (labels == label)
            cluster_points = X[mask].values
            center = centers[label]
            
            # 计算到中心的距离
            distances = np.sqrt(((cluster_points - center) ** 2).sum(axis=1))
            closest_idx = np.argsort(distances)[:min(5, len(distances))]
            
            # 获取原始索引
            original_indices = np.where(mask)[0][closest_idx]
            
            # 保存代表性样本
            cluster_samples[int(label)] = original_indices.tolist()
        
        # 计算轮廓系数
        sil_score = silhouette_score(X, labels) if len(unique_labels) > 1 else 0
        
        return {
            'n_clusters': n_clusters,
            'cluster_sizes': cluster_sizes,
            'silhouette_score': sil_score,
            'feature_importance': feature_importance,
            'cluster_centers': centers.tolist(),
            'cluster_samples': cluster_samples
        }
    
    else:
        raise ValueError(f"不支持的聚类算法: {algorithm}") 