#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
回归和分类分析模块
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
from analysispy.utils import db, visualization
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.tree import DecisionTreeRegressor, DecisionTreeClassifier
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import mean_squared_error, r2_score, accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, classification_report
from sklearn.inspection import permutation_importance
from sklearn.svm import SVC

def run_app():
    """运行回归与分类分析应用"""
    st.header("回归与分类分析")
    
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
    
    # 创建两个子标签页
    tab1, tab2 = st.tabs(["回归分析", "分类分析"])
    
    # 1. 回归分析
    with tab1:
        st.subheader("回归分析")
        
        # 数据准备
        num_columns = df.select_dtypes(include=['float', 'int']).columns.tolist()
        cat_columns = df.select_dtypes(include=['object', 'category']).columns.tolist()
        
        if len(num_columns) < 2:
            st.warning("回归分析需要至少两个数值变量")
            return
        
        # 创建左右布局
        left_col, right_col = st.columns([1, 2])
        
        # 左侧参数配置区域
        with left_col:
            st.subheader("参数配置")
        
        # 选择目标变量和特征变量
        st.write("**选择变量**")
        target_var = st.selectbox("选择目标变量 (因变量)", num_columns)
        
        # 从特征中排除目标变量
        available_features = [col for col in num_columns if col != target_var]
        
        # 选择数值特征
        selected_num_features = st.multiselect(
            "选择数值特征变量",
            available_features,
            default=available_features[:min(3, len(available_features))]
        )
        
        # 选择类别特征（将转换为虚拟变量）
        selected_cat_features = st.multiselect(
            "选择类别特征变量（将转换为虚拟变量）",
            cat_columns
        )
        
        # 合并所有选定的特征
        selected_features = selected_num_features + selected_cat_features
        
        if not selected_features:
            st.warning("请至少选择一个特征变量")
            return
        
        # 创建训练集和测试集
        st.write("**训练集与测试集设置**")
        test_size = st.slider("测试集比例", min_value=0.1, max_value=0.5, value=0.2, step=0.05)
        random_state = st.number_input("随机种子", value=42, min_value=0, max_value=1000, step=1)
        
        # 选择回归模型
        st.write("**选择回归模型**")
        model_type = st.selectbox(
            "模型类型",
            ["线性回归", "决策树回归", "随机森林回归"]
        )
        
        # 模型参数设置
        if model_type == "决策树回归":
            max_depth = st.slider("最大深度", min_value=1, max_value=20, value=5)
            min_samples_split = st.slider("最小分裂样本数", min_value=2, max_value=20, value=2)
        elif model_type == "随机森林回归":
            n_estimators = st.slider("树的数量", min_value=10, max_value=200, value=100, step=10)
            max_depth = st.slider("最大深度", min_value=1, max_value=20, value=5)
        
        # 执行按钮
        if st.button("运行回归分析"):
            # 数据准备
            X, y = prepare_data(df, target_var, selected_num_features, selected_cat_features)
            
            if len(X) == 0:
                st.error("处理后没有有效数据，请检查数据是否存在缺失值")
                return
            
            st.write(f"处理后的数据集大小: {X.shape[0]} 行, {X.shape[1]} 列")
            
            # 设置模型参数
            params = {}
            if model_type == "决策树回归":
                params = {'max_depth': max_depth, 'min_samples_split': min_samples_split}
            elif model_type == "随机森林回归":
                params = {'n_estimators': n_estimators, 'max_depth': max_depth}
            
            # 训练模型并获取结果
            with st.spinner("模型训练中..."):
                results = train_model(X, y, model_type, params, test_size, random_state)
            
            # 将结果保存到session_state以便在右侧显示
            st.session_state.regression_results = results
            st.session_state.regression_model_type = model_type
        
        # 右侧结果区域
        with right_col:
            # 数据预览
            st.subheader("数据预览")
            st.dataframe(df.head(5))
            
            # 创建结果标签页
            result_tab1, result_tab2, result_tab3 = st.tabs(["结果", "图表", "报告"])
            
            # 检查是否有分析结果
            if 'regression_results' in st.session_state:
                results = st.session_state.regression_results
                model_type = st.session_state.regression_model_type
                
                # 分析结果标签页
                with result_tab1:
                    # 显示模型评估指标
                    st.subheader("模型评估指标")
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("训练集 MSE", f"{results['train_mse']:.4f}")
                    with col2:
                        st.metric("测试集 MSE", f"{results['test_mse']:.4f}")
                    with col3:
                        st.metric("训练集 R²", f"{results['train_r2']:.4f}")
                    with col4:
                        st.metric("测试集 R²", f"{results['test_r2']:.4f}")
                
                # 分析图表标签页
                with result_tab2:
                    # 绘制实际值与预测值的对比图
                    st.subheader("实际值与预测值对比")
                    
                    # 测试集上的预测
                    fig = plt.figure(figsize=(10, 6))
                    plt.scatter(results['y_test'], results['y_test_pred'], alpha=0.5)
                    plt.plot([y.min(), y.max()], [y.min(), y.max()], 'k--')
                    plt.xlabel('实际值')
                    plt.ylabel('预测值')
                    plt.title('测试集上的实际值与预测值对比')
                    plt.grid(alpha=0.3)
                    st.pyplot(fig)
                    
                        # 残差分析
                    st.subheader("残差分析")
                    residuals = results['y_test'] - results['y_test_pred']
                    
                    fig = plt.figure(figsize=(12, 5))
                    plt.subplot(1, 2, 1)
                    plt.scatter(results['y_test_pred'], residuals, alpha=0.5)
                    plt.axhline(y=0, color='r', linestyle='-')
                    plt.xlabel('预测值')
                    plt.ylabel('残差')
                    plt.title('残差与预测值')
                    plt.grid(alpha=0.3)
                    
                    plt.subplot(1, 2, 2)
                    plt.hist(residuals, bins=20, alpha=0.7)
                    plt.xlabel('残差')
                    plt.ylabel('频次')
                    plt.title('残差分布')
                    plt.grid(alpha=0.3)
                    
                    plt.tight_layout()
                    st.pyplot(fig)
                    
                    # 特征重要性
                    st.subheader("特征重要性")
                    importance_df = pd.DataFrame({
                        '特征': results['feature_names'],
                        '重要性': results['feature_importance']
                    })
                    importance_df = importance_df.sort_values('重要性', ascending=False)
                    
                    fig = px.bar(
                        importance_df, 
                        x='特征', 
                        y='重要性', 
                        title="特征重要性",
                        color='重要性'
                    )
                    st.plotly_chart(fig)
                
                # 分析报告标签页
                with result_tab3:
                    # 显示结果解释
                    st.subheader("模型解释")
                    
                    if results['test_r2'] < 0:
                        st.warning("警告: 测试集R²为负值，模型表现差于简单的平均值预测")
                    
                    # 模型比较
                    if model_type == "线性回归":
                        st.write("**线性回归系数**")
                        coef_df = pd.DataFrame({
                            '特征': results['feature_names'],
                            '系数': results['model'].coef_
                        })
                        st.dataframe(coef_df)
                        
                        st.write(f"截距 (Intercept): {results['model'].intercept_:.4f}")
                        
                        # 线性回归方程
                        equation = f"y = {results['model'].intercept_:.4f}"
                        for feature, coef in zip(results['feature_names'], results['model'].coef_):
                            sign = "+" if coef >= 0 else ""
                            equation += f" {sign}{coef:.4f}×{feature}"
                        st.write("**回归方程:**")
                        st.write(equation)
                    else:
                        # 如果没有分析结果，显示提示信息
                        with result_tab1:
                            st.info("请在左侧配置参数并执行分析")
                        with result_tab2:
                            st.info("分析图表将显示在这里")
                        with result_tab3:
                            st.info("分析报告将显示在这里")
    
    # 2. 分类分析
    with tab2:
        st.subheader("分类分析")
        
        # 数据准备
        num_columns = df.select_dtypes(include=['float', 'int']).columns.tolist()
        cat_columns = df.select_dtypes(include=['object', 'category']).columns.tolist()
        all_columns = num_columns + cat_columns
        
        # 创建左右布局
        left_col, right_col = st.columns([1, 2])
        
        # 左侧参数配置区域
        with left_col:
            st.subheader("参数配置")
            
            # 选择目标变量和特征变量
            st.write("**选择变量**")
            target_var = st.selectbox("选择目标变量（分类标签）", all_columns, key="class_target")
            
            # 从特征中排除目标变量
            available_features = [col for col in all_columns if col != target_var]
        
        # 选择特征
            selected_features = st.multiselect(
                "选择特征变量",
                available_features,
                default=available_features[:min(3, len(available_features))],
                key="class_features"
            )
        
        if not selected_features:
            st.warning("请至少选择一个特征变量")
            return
        
        # 创建训练集和测试集
        st.write("**训练集与测试集设置**")
        test_size = st.slider("测试集比例", min_value=0.1, max_value=0.5, value=0.2, step=0.05, key="class_test_size")
        random_state = st.number_input("随机种子", value=42, min_value=0, max_value=1000, step=1, key="class_random_state")
        
        # 选择分类模型
        st.write("**选择分类模型**")
        model_type = st.selectbox(
            "模型类型",
            ["逻辑回归", "决策树", "随机森林", "支持向量机"],
            key="class_model_type"
        )
        
        # 模型参数设置
        if model_type == "逻辑回归":
            c_param = st.slider("正则化参数 C", min_value=0.01, max_value=10.0, value=1.0, step=0.01, key="logreg_c")
        elif model_type == "决策树":
            max_depth = st.slider("最大深度", min_value=1, max_value=20, value=5, key="dt_max_depth")
            min_samples_split = st.slider("最小分裂样本数", min_value=2, max_value=20, value=2, key="dt_min_samples")
        elif model_type == "随机森林":
            n_estimators = st.slider("树的数量", min_value=10, max_value=200, value=100, step=10, key="rf_n_estimators")
            max_depth = st.slider("最大深度", min_value=1, max_value=20, value=5, key="rf_max_depth")
        elif model_type == "支持向量机":
            kernel = st.selectbox("核函数", ["linear", "poly", "rbf", "sigmoid"], key="svm_kernel")
            c_param = st.slider("C参数", min_value=0.01, max_value=10.0, value=1.0, step=0.01, key="svm_c")
        
        # 执行按钮
        if st.button("运行分类分析"):
            # 检查目标变量的类别数
            if target_var in cat_columns:
                n_classes = df[target_var].nunique()
                if n_classes < 2:
                    st.error("目标变量必须至少有两个类别")
                    return
            else:
                # 如果目标是数值型，检查是否适合分类
                unique_values = df[target_var].nunique()
                if unique_values > 10:
                    st.warning(f"目标变量有 {unique_values} 个不同的值。确定这是分类问题而非回归问题？")
                    
            # 数据准备
            X, y = prepare_classification_data(df, target_var, selected_features)
            
            if len(X) == 0:
                st.error("处理后没有有效数据，请检查数据是否存在缺失值")
                return
            
            st.write(f"处理后的数据集大小: {X.shape[0]} 行, {X.shape[1]} 列")
            st.write(f"目标变量类别数: {len(np.unique(y))}")
            
            # 设置模型参数
            params = {}
            if model_type == "逻辑回归":
                params = {'C': c_param}
            elif model_type == "决策树":
                params = {'max_depth': max_depth, 'min_samples_split': min_samples_split}
            elif model_type == "随机森林":
                params = {'n_estimators': n_estimators, 'max_depth': max_depth}
            elif model_type == "支持向量机":
                params = {'kernel': kernel, 'C': c_param}
            
            # 训练模型并获取结果
            with st.spinner("模型训练中..."):
                results = train_classification_model(X, y, model_type, params, test_size, random_state)
                    
            # 将结果保存到session_state以便在右侧显示
            st.session_state.classification_results = results
            st.session_state.classification_model_type = model_type
            st.session_state.classification_target = target_var
        
        # 右侧结果区域
        with right_col:
            # 数据预览
            st.subheader("数据预览")
            st.dataframe(df.head(5))
            
            # 创建结果标签页
            result_tab1, result_tab2, result_tab3 = st.tabs(["结果", "图表", "报告"])
            
            # 检查是否有分析结果
            if 'classification_results' in st.session_state:
                results = st.session_state.classification_results
                model_type = st.session_state.classification_model_type
                target_var = st.session_state.classification_target
                
                # 分析结果标签页
                with result_tab1:
                    # 显示模型评估指标
                    st.subheader("模型评估指标")
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("测试集准确率", f"{results['test_accuracy']:.4f}")
                    with col2:
                        st.metric("测试集精确率", f"{results['test_precision']:.4f}")
                    with col3:
                        st.metric("测试集召回率", f"{results['test_recall']:.4f}")
                    with col4:
                        st.metric("测试集F1分数", f"{results['test_f1']:.4f}")
                
                    # 分类报告
                    st.subheader("分类报告")
                    st.dataframe(results['classification_report'])
                
                # 分析图表标签页
                with result_tab2:
                    # 绘制混淆矩阵
                    st.subheader("混淆矩阵")
                    fig, ax = plt.subplots(figsize=(10, 8))
                    sns.heatmap(results['confusion_matrix'], annot=True, fmt='d', cmap='Blues', ax=ax)
                    plt.xlabel('预测类别')
                    plt.ylabel('真实类别')
                    plt.title('混淆矩阵')
                    st.pyplot(fig)
                
                # 特征重要性
                    if 'feature_importance' in results:
                        st.subheader("特征重要性")
                        importance_df = pd.DataFrame({
                            '特征': results['feature_names'],
                            '重要性': results['feature_importance']
                        })
                        importance_df = importance_df.sort_values('重要性', ascending=False)
                        
                        fig = px.bar(
                            importance_df, 
                            x='特征', 
                            y='重要性', 
                            title="特征重要性",
                            color='重要性'
                        )
                        st.plotly_chart(fig)
                
                    # 如果是二分类问题且模型支持概率预测，则显示ROC曲线
                    if results['is_binary'] and 'roc_auc' in results:
                        st.subheader("ROC曲线")
                        fig = plt.figure(figsize=(10, 6))
                        plt.plot(results['fpr'], results['tpr'], label=f'AUC = {results["roc_auc"]:.4f}')
                        plt.plot([0, 1], [0, 1], 'k--')
                        plt.xlabel('假正例率 (FPR)')
                        plt.ylabel('真正例率 (TPR)')
                        plt.title('ROC曲线')
                        plt.legend(loc='lower right')
                        plt.grid(alpha=0.3)
                        st.pyplot(fig)
                
                # 分析报告标签页
                with result_tab3:
                    # 显示结果解释
                    st.subheader("模型解释")
                    
                    # 根据准确率给出反馈
                    accuracy = results['test_accuracy']
                    if accuracy < 0.6:
                        st.warning("模型准确率较低，可能需要：")
                        st.write("- 尝试更多特征或不同的特征组合")
                        st.write("- 考虑使用更复杂的模型")
                        st.write("- 检查数据质量和类别平衡性")
                    elif accuracy < 0.8:
                        st.info("模型准确率一般，可以考虑：")
                        st.write("- 特征工程优化")
                        st.write("- 调整模型参数")
                        st.write("- 尝试集成方法")
                    else:
                        st.success("模型准确率较高！可以考虑：")
                        st.write("- 检查是否过拟合")
                        st.write("- 评估模型在真实环境中的表现")
                    
                    # 模型特定解释
                    if model_type == "逻辑回归" and results['is_binary']:
                        st.write("**逻辑回归系数**")
                        coef_df = pd.DataFrame({
                            '特征': results['feature_names'],
                            '系数': results['model'].coef_[0]
                        })
                        coef_df = coef_df.sort_values('系数', ascending=False)
                        st.dataframe(coef_df)
                        
                        st.write(f"截距 (Intercept): {results['model'].intercept_[0]:.4f}")
                        
                        st.write("**特征影响解释:**")
                        st.write("- 正系数表示该特征增加会提高样本被分类为正类的概率")
                        st.write("- 负系数表示该特征增加会降低样本被分类为正类的概率")
                        st.write("- 系数绝对值越大，表示该特征对预测结果的影响越大")
            else:
                # 如果没有分析结果，显示提示信息
                with result_tab1:
                    st.info("请在左侧配置参数并执行分析")
                with result_tab2:
                    st.info("分析图表将显示在这里")
                with result_tab3:
                    st.info("分析报告将显示在这里")

# 数据处理函数
def prepare_data(df, target, num_features, cat_features):
    # 删除有缺失值的行
    data = df[num_features + cat_features + [target]].dropna()
    
    # 处理类别特征 - 转换为虚拟变量
    if cat_features:
        data = pd.get_dummies(data, columns=cat_features, drop_first=True)
    
    # 准备特征和目标变量
    X = data.drop(target, axis=1)
    y = data[target]
    
    return X, y

# 训练模型函数
def train_model(X, y, model_type, params=None, test_size=0.2, random_state=42):
    # 拆分训练集和测试集
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )
    
    # 标准化特征
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # 创建模型
    if model_type == "线性回归":
        model = LinearRegression()
    elif model_type == "决策树回归":
        model = DecisionTreeRegressor(
            max_depth=params['max_depth'],
            min_samples_split=params['min_samples_split'],
            random_state=random_state
        )
    elif model_type == "随机森林回归":
        model = RandomForestRegressor(
            n_estimators=params['n_estimators'],
            max_depth=params['max_depth'],
            random_state=random_state
        )
    
    # 训练模型
    model.fit(X_train_scaled, y_train)
    
    # 预测
    y_train_pred = model.predict(X_train_scaled)
    y_test_pred = model.predict(X_test_scaled)
    
    # 计算指标
    train_mse = mean_squared_error(y_train, y_train_pred)
    test_mse = mean_squared_error(y_test, y_test_pred)
    train_rmse = np.sqrt(train_mse)
    test_rmse = np.sqrt(test_mse)
    train_r2 = r2_score(y_train, y_train_pred)
    test_r2 = r2_score(y_test, y_test_pred)
    
    # 计算特征重要性
    if model_type == "线性回归":
        feature_importance = model.coef_
    else:
        feature_importance = model.feature_importances_
    
    return {
        'model': model,
        'X_train': X_train, 'X_test': X_test,
        'y_train': y_train, 'y_test': y_test,
        'X_train_scaled': X_train_scaled, 'X_test_scaled': X_test_scaled,
        'y_train_pred': y_train_pred, 'y_test_pred': y_test_pred,
        'train_mse': train_mse, 'test_mse': test_mse,
        'train_rmse': train_rmse, 'test_rmse': test_rmse,
        'train_r2': train_r2, 'test_r2': test_r2,
        'feature_importance': feature_importance,
        'feature_names': X.columns
    }

# 数据处理函数 - 分类
def prepare_classification_data(df, target, features):
    # 删除有缺失值的行
    data = df[features + [target]].dropna()
    
    # 对目标变量进行编码
    le = LabelEncoder()
    
    # 处理类别特征 - 转换为虚拟变量
    cat_features = data.select_dtypes(include=['object', 'category']).columns.tolist()
    if cat_features:
        data = pd.get_dummies(data, columns=[col for col in cat_features if col != target], drop_first=True)
    
    # 如果目标变量是类别型，进行编码
    if target in cat_features:
        data[target] = le.fit_transform(data[target])
    
    # 准备特征和目标变量
    X = data.drop(target, axis=1)
    y = data[target]
    
    # 返回处理后的数据和类别名称
    class_names = le.classes_ if target in cat_features else None
    
    return X, y

# 训练分类模型函数
def train_classification_model(X, y, model_type, params=None, test_size=0.2, random_state=42):
    # 拆分训练集和测试集
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )
    
    # 标准化特征
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # 检查是否为二分类问题
    is_binary = len(np.unique(y)) == 2
    
    # 创建模型
    if model_type == "逻辑回归":
        model = LogisticRegression(
            C=params['C'],
            max_iter=1000,
            random_state=random_state,
            multi_class='auto'
        )
    elif model_type == "决策树":
        model = DecisionTreeClassifier(
            max_depth=params['max_depth'],
            min_samples_split=params['min_samples_split'],
            random_state=random_state
        )
    elif model_type == "随机森林":
        model = RandomForestClassifier(
            n_estimators=params['n_estimators'],
            max_depth=params['max_depth'],
            random_state=random_state
        )
    elif model_type == "支持向量机":
        model = SVC(
            kernel=params['kernel'],
            C=params['C'],
            probability=True,
            random_state=random_state
        )
    
    # 训练模型
    model.fit(X_train_scaled, y_train)
    
    # 预测
    y_train_pred = model.predict(X_train_scaled)
    y_test_pred = model.predict(X_test_scaled)
    
    # 对于支持概率输出的模型，获取概率预测
    y_test_prob = None
    if hasattr(model, "predict_proba"):
        y_test_prob = model.predict_proba(X_test_scaled)
    
    # 计算评估指标
    train_accuracy = accuracy_score(y_train, y_train_pred)
    test_accuracy = accuracy_score(y_test, y_test_pred)
    
    # 计算精确率、召回率和F1分数
    # 对于多分类问题，使用加权平均
    test_precision = precision_score(y_test, y_test_pred, average='weighted', zero_division=0)
    test_recall = recall_score(y_test, y_test_pred, average='weighted', zero_division=0)
    test_f1 = f1_score(y_test, y_test_pred, average='weighted', zero_division=0)
    
    # 计算混淆矩阵
    cm = confusion_matrix(y_test, y_test_pred)
    
    # 计算特征重要性
    feature_importance = None
    if hasattr(model, "feature_importances_"):
        feature_importance = model.feature_importances_
    elif hasattr(model, "coef_"):
        # 对于逻辑回归，系数可以作为特征重要性
        if is_binary:
            feature_importance = model.coef_[0]
        else:
            # 对于多分类，取每个类别系数的平均绝对值
            feature_importance = np.mean(np.abs(model.coef_), axis=0)
    
    # 计算ROC曲线和AUC（仅对二分类问题）
    fpr, tpr, roc_auc = None, None, None
    if is_binary and y_test_prob is not None:
        from sklearn.metrics import roc_curve, auc
        fpr, tpr, _ = roc_curve(y_test, y_test_prob[:, 1])
        roc_auc = auc(fpr, tpr)
        
    # 生成分类报告
    report = classification_report(
        y_test, 
        y_test_pred,
        output_dict=True
    )
    
    # 转换为DataFrame以便显示
    report_df = pd.DataFrame(report).transpose()
    
    return {
        'model': model,
        'X_train': X_train, 'X_test': X_test,
        'y_train': y_train, 'y_test': y_test,
        'X_train_scaled': X_train_scaled, 'X_test_scaled': X_test_scaled,
        'y_train_pred': y_train_pred, 'y_test_pred': y_test_pred,
        'y_test_prob': y_test_prob,
        'train_accuracy': train_accuracy, 'test_accuracy': test_accuracy,
        'test_precision': test_precision, 'test_recall': test_recall, 'test_f1': test_f1,
        'confusion_matrix': cm,
        'feature_importance': feature_importance,
        'feature_names': X.columns,
        'is_binary': is_binary,
        'classification_report': report_df,
        'fpr': fpr, 'tpr': tpr, 'roc_auc': roc_auc
    } 