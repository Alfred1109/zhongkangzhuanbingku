#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
假设检验分析模块
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from analysispy.utils import db, visualization
from scipy import stats

def run_app():
    """运行假设检验分析应用"""
    st.header("假设检验")
    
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
    
    # 左侧参数配置区域
    with left_col:
        st.subheader("参数配置")
        
        # 选择检验类型
        test_type = st.selectbox(
            "选择检验类型",
            ["单样本t检验", "独立样本t检验", "配对样本t检验", "单因素方差分析(ANOVA)", 
             "卡方检验", "相关性检验"]
        )
        
        # 根据检验类型显示相应的参数配置
        if test_type == "单样本t检验":
            num_columns = df.select_dtypes(include=['float', 'int']).columns.tolist()
            if num_columns:
                test_var = st.selectbox("选择检验变量", num_columns)
                test_value = st.number_input("假设检验值", value=0.0)
                alpha = st.slider("显著性水平", min_value=0.01, max_value=0.10, value=0.05, step=0.01)
                alt_hypothesis = st.radio("备择假设", ["双尾", "左尾", "右尾"])
                
                if st.button("执行检验"):
                    # 将检验参数和结果保存到session_state
                    st.session_state.hypothesis_params = {
                        "test_type": test_type,
                        "test_var": test_var,
                        "test_value": test_value,
                        "alpha": alpha,
                        "alt_hypothesis": alt_hypothesis
                    }
                    
                    # 移除缺失值
                    data = df[test_var].dropna()
                    
                    # 进行t检验
                    if alt_hypothesis == "双尾":
                        alternative = "two-sided"
                    elif alt_hypothesis == "左尾":
                        alternative = "less"
                    else:  # 右尾
                        alternative = "greater"
                    
                    t_stat, p_value = stats.ttest_1samp(data, test_value, alternative=alternative)
                    
                    # 计算临界值和其他结果
                    df_t = len(data) - 1  # 自由度
                    if alt_hypothesis == "双尾":
                        t_crit = stats.t.ppf(1 - alpha/2, df_t)
                    elif alt_hypothesis == "左尾":
                        t_crit = stats.t.ppf(alpha, df_t)
                    else:  # 右尾
                        t_crit = stats.t.ppf(1 - alpha, df_t)
                    
                    # 保存检验结果
                    st.session_state.hypothesis_result = {
                        "data": data,
                        "t_stat": t_stat,
                        "p_value": p_value,
                        "df_t": df_t,
                        "t_crit": t_crit
                    }
            else:
                st.error("数据集中没有数值型变量，无法执行t检验")
        
        elif test_type == "独立样本t检验":
            num_columns = df.select_dtypes(include=['float', 'int']).columns.tolist()
            cat_columns = df.select_dtypes(include=['object', 'category']).columns.tolist()
            
            if num_columns and cat_columns:
                test_var = st.selectbox("选择检验变量(数值)", num_columns)
                group_var = st.selectbox("选择分组变量(类别)", cat_columns)
                
                # 获取唯一值作为组别
                groups = df[group_var].unique().tolist()
                if len(groups) < 2:
                    st.error(f"分组变量 {group_var} 至少需要有两个不同的类别")
                elif len(groups) == 2:
                    group1, group2 = groups
                    st.write(f"分组1: {group1}")
                    st.write(f"分组2: {group2}")
                    
                    alpha = st.slider("显著性水平", min_value=0.01, max_value=0.10, value=0.05, step=0.01)
                    equal_var = st.checkbox("假设等方差", value=True)
                    alt_hypothesis = st.radio("备择假设", ["双尾", "左尾", "右尾"])
                    
                    if st.button("执行检验"):
                        # 将检验参数保存到session_state
                        st.session_state.hypothesis_params = {
                            "test_type": test_type,
                            "test_var": test_var,
                            "group_var": group_var,
                            "group1": group1,
                            "group2": group2,
                            "alpha": alpha,
                            "equal_var": equal_var,
                            "alt_hypothesis": alt_hypothesis
                        }
                        
                        # 获取两组数据
                        group1_data = df[df[group_var] == group1][test_var].dropna()
                        group2_data = df[df[group_var] == group2][test_var].dropna()
                        
                        # 检查样本量
                        if len(group1_data) < 2 or len(group2_data) < 2:
                            st.error("每组至少需要2个有效观测值")
                            return
                        
                        # 进行t检验
                        if alt_hypothesis == "双尾":
                            alternative = "two-sided"
                        elif alt_hypothesis == "左尾":
                            alternative = "less"
                        else:  # 右尾
                            alternative = "greater"
                        
                        t_stat, p_value = stats.ttest_ind(group1_data, group2_data, 
                                                          equal_var=equal_var, 
                                                          alternative=alternative)
                        
                        # 计算均值差的95%置信区间和其他结果
                        mean_diff = group1_data.mean() - group2_data.mean()
                        
                        if equal_var:
                            # 合并标准差
                            n1, n2 = len(group1_data), len(group2_data)
                            df_t = n1 + n2 - 2
                            pooled_std = np.sqrt(((n1-1)*group1_data.std()**2 + (n2-1)*group2_data.std()**2) / df_t)
                            std_err = pooled_std * np.sqrt(1/n1 + 1/n2)
                        else:
                            # Welch-Satterthwaite
                            std_err = np.sqrt(group1_data.std()**2/len(group1_data) + 
                                              group2_data.std()**2/len(group2_data))
                            df_t = ((group1_data.std()**2/len(group1_data) + 
                                     group2_data.std()**2/len(group2_data))**2) / \
                                  ((group1_data.std()**4/(len(group1_data)**2 * (len(group1_data)-1)) + \
                                   group2_data.std()**4/(len(group2_data)**2 * (len(group2_data)-1))))
                        
                        t_crit = stats.t.ppf(1-alpha/2, df_t)
                        ci_lower = mean_diff - t_crit * std_err
                        ci_upper = mean_diff + t_crit * std_err
                        
                        # 效应量计算
                        cohen_d = (group1_data.mean() - group2_data.mean()) / np.sqrt(
                            ((len(group1_data) - 1) * group1_data.var() + 
                              (len(group2_data) - 1) * group2_data.var()) / 
                            (len(group1_data) + len(group2_data) - 2)
                        )
                        
                        # Levene方差齐性检验
                        f_stat, p_levene = stats.levene(group1_data, group2_data)
                        
                        # 保存检验结果
                        st.session_state.hypothesis_result = {
                            "group1_data": group1_data,
                            "group2_data": group2_data,
                            "t_stat": t_stat,
                            "p_value": p_value,
                            "df_t": df_t,
                            "mean_diff": mean_diff,
                            "ci_lower": ci_lower,
                            "ci_upper": ci_upper,
                            "cohen_d": cohen_d,
                            "f_stat": f_stat,
                            "p_levene": p_levene
                        }
                else:
                    st.info(f"分组变量 {group_var} 有 {len(groups)} 个类别，建议使用方差分析")
            
            elif not num_columns:
                st.error("数据集中没有数值型变量，无法执行t检验")
            elif not cat_columns:
                st.error("数据集中没有分类变量，无法执行独立样本t检验")
        
        # 其他检验类型的参数配置将在后续实现
        else:
            st.info(f"{test_type} 功能正在开发中...")
    
    # 右侧结果区域
    with right_col:
        # 数据预览
        st.subheader("数据预览")
        if table_name:
            preview_data = df.head(10)
            st.dataframe(preview_data, use_container_width=True)
        
        # 创建结果标签页
        result_tab1, result_tab2, result_tab3 = st.tabs(["结果", "图表", "报告"])
        
        # 检查是否有检验结果
        if 'hypothesis_params' in st.session_state and 'hypothesis_result' in st.session_state:
            params = st.session_state.hypothesis_params
            result = st.session_state.hypothesis_result
            
            # 根据检验类型显示相应的结果
            if params["test_type"] == "单样本t检验":
                display_one_sample_ttest_results(result_tab1, result_tab2, result_tab3, params, result)
            elif params["test_type"] == "独立样本t检验":
                display_independent_ttest_results(result_tab1, result_tab2, result_tab3, params, result)
        else:
            # 初始状态或重置状态
            with result_tab1:
                st.info("请在左侧配置参数并执行检验")
            with result_tab2:
                st.info("检验结果图表将显示在这里")
            with result_tab3:
                st.info("检验报告将显示在这里")


# 显示单样本t检验结果函数
def display_one_sample_ttest_results(result_tab1, result_tab2, result_tab3, params, result):
    """显示单样本t检验结果"""
    test_var = params["test_var"]
    test_value = params["test_value"]
    alpha = params["alpha"]
    alt_hypothesis = params["alt_hypothesis"]
    
    data = result["data"]
    t_stat = result["t_stat"]
    p_value = result["p_value"]
    df_t = result["df_t"]
    t_crit = result["t_crit"]
    
    # 在分析结果标签页显示结果
    with result_tab1:
        st.subheader("单样本t检验结果")
        
        st.write(f"**检验变量**: {test_var}")
        st.write(f"**假设检验值**: {test_value}")
        st.write(f"**样本量**: {len(data)}")
        st.write(f"**样本均值**: {data.mean():.4f}")
        st.write(f"**样本标准差**: {data.std():.4f}")
        st.write(f"**t统计量**: {t_stat:.4f}")
        st.write(f"**p值**: {p_value:.4f}")
        
        # 检验结论
        if p_value < alpha:
            st.success(f"在显著性水平 α={alpha} 下，拒绝原假设。")
            if alt_hypothesis == "双尾":
                st.write(f"结论：{test_var} 的总体均值与 {test_value} 存在显著差异。")
            elif alt_hypothesis == "左尾":
                st.write(f"结论：{test_var} 的总体均值显著小于 {test_value}。")
            else:
                st.write(f"结论：{test_var} 的总体均值显著大于 {test_value}。")
        else:
            st.info(f"在显著性水平 α={alpha} 下，未能拒绝原假设。")
            if alt_hypothesis == "双尾":
                st.write(f"结论：无足够证据表明 {test_var} 的总体均值与 {test_value} 存在显著差异。")
            elif alt_hypothesis == "左尾":
                st.write(f"结论：无足够证据表明 {test_var} 的总体均值显著小于 {test_value}。")
            else:
                st.write(f"结论：无足够证据表明 {test_var} 的总体均值显著大于 {test_value}。")
    
    # 在分析图表标签页显示图表
    with result_tab2:
        st.subheader("检验变量分布与假设值")
        
        # 绘制分布图与假设值
        fig = plt.figure(figsize=(10, 6))
        sns.histplot(data, kde=True)
        plt.axvline(x=test_value, color='red', linestyle='--', label=f'假设值 = {test_value}')
        plt.axvline(x=data.mean(), color='green', linestyle='-', label=f'样本均值 = {data.mean():.4f}')
        plt.title(f"{test_var} 分布与假设值比较")
        plt.xlabel(test_var)
        plt.ylabel("频次")
        plt.legend()
        plt.grid(alpha=0.3)
        st.pyplot(fig)
        
        # 绘制t分布和临界值
        fig = plt.figure(figsize=(10, 6))
        x = np.linspace(-5, 5, 1000)
        y = stats.t.pdf(x, df_t)
        plt.plot(x, y, label=f't分布(自由度={df_t})')
        
        # 标记临界值
        if alt_hypothesis == "双尾":
            plt.axvline(x=t_crit, color='red', linestyle='--', label=f'临界值 = ±{t_crit:.4f}')
            plt.axvline(x=-t_crit, color='red', linestyle='--')
        elif alt_hypothesis == "左尾":
            plt.axvline(x=t_crit, color='red', linestyle='--', label=f'临界值 = {t_crit:.4f}')
        else:  # 右尾
            plt.axvline(x=t_crit, color='red', linestyle='--', label=f'临界值 = {t_crit:.4f}')
        
        # 标记检验统计量
        plt.axvline(x=t_stat, color='blue', linestyle='-', label=f't统计量 = {t_stat:.4f}')
        
        plt.title(f"t分布、临界值与检验统计量(α={alpha})")
        plt.xlabel("t值")
        plt.ylabel("密度")
        plt.legend()
        plt.grid(alpha=0.3)
        st.pyplot(fig)
    
    # 在分析报告标签页显示报告
    with result_tab3:
        st.subheader("检验报告")
        
        st.markdown("""
        ## 单样本t检验报告
        
        ### 检验概述
        单样本t检验用于检验一个样本的均值是否与已知或假设的总体均值有显著差异。
        
        ### 检验假设
        - 原假设 (H₀): 总体均值等于假设值
        - 备择假设 (H₁): 根据选择的检验类型而定
        
        ### 检验条件
        1. 样本来自正态分布或样本量足够大（根据中心极限定理）
        2. 样本独立
        
        ### 检验结果
        """)
        
        st.write(f"**检验变量**: {test_var}")
        st.write(f"**假设检验值**: {test_value}")
        st.write(f"**备择假设类型**: {alt_hypothesis}")
        st.write(f"**样本量**: {len(data)}")
        st.write(f"**样本均值**: {data.mean():.4f}")
        st.write(f"**样本标准差**: {data.std():.4f}")
        st.write(f"**标准误差**: {data.std() / np.sqrt(len(data)):.4f}")
        st.write(f"**t统计量**: {t_stat:.4f}")
        st.write(f"**p值**: {p_value:.4f}")
        st.write(f"**显著性水平**: {alpha}")
        
        # 检验结论
        if p_value < alpha:
            st.success(f"**结论**: 在显著性水平 α={alpha} 下，拒绝原假设。")
            if alt_hypothesis == "双尾":
                st.write(f"数据提供了足够的证据表明 {test_var} 的总体均值与 {test_value} 存在显著差异。")
            elif alt_hypothesis == "左尾":
                st.write(f"数据提供了足够的证据表明 {test_var} 的总体均值显著小于 {test_value}。")
            else:
                st.write(f"数据提供了足够的证据表明 {test_var} 的总体均值显著大于 {test_value}。")
        else:
            st.info(f"**结论**: 在显著性水平 α={alpha} 下，未能拒绝原假设。")
            if alt_hypothesis == "双尾":
                st.write(f"无足够证据表明 {test_var} 的总体均值与 {test_value} 存在显著差异。")
            elif alt_hypothesis == "左尾":
                st.write(f"无足够证据表明 {test_var} 的总体均值显著小于 {test_value}。")
            else:
                st.write(f"无足够证据表明 {test_var} 的总体均值显著大于 {test_value}。")


# 显示独立样本t检验结果函数
def display_independent_ttest_results(result_tab1, result_tab2, result_tab3, params, result):
    """显示独立样本t检验结果"""
    test_var = params["test_var"]
    group_var = params["group_var"]
    group1 = params["group1"]
    group2 = params["group2"]
    alpha = params["alpha"]
    equal_var = params["equal_var"]
    alt_hypothesis = params["alt_hypothesis"]
    
    group1_data = result["group1_data"]
    group2_data = result["group2_data"]
    t_stat = result["t_stat"]
    p_value = result["p_value"]
    df_t = result["df_t"]
    mean_diff = result["mean_diff"]
    ci_lower = result["ci_lower"]
    ci_upper = result["ci_upper"]
    cohen_d = result["cohen_d"]
    f_stat = result["f_stat"]
    p_levene = result["p_levene"]
    
    # 在分析结果标签页显示结果
    with result_tab1:
        st.subheader("独立样本t检验结果")
        
        st.write(f"**检验变量**: {test_var}")
        st.write(f"**分组变量**: {group_var}")
        st.write(f"**组1 ({group1})**: 样本量 = {len(group1_data)}, 均值 = {group1_data.mean():.4f}, 标准差 = {group1_data.std():.4f}")
        st.write(f"**组2 ({group2})**: 样本量 = {len(group2_data)}, 均值 = {group2_data.mean():.4f}, 标准差 = {group2_data.std():.4f}")
        st.write(f"**均值差**: {mean_diff:.4f}")
        st.write(f"**等方差假设**: {'是' if equal_var else '否'}")
        st.write(f"**t统计量**: {t_stat:.4f}")
        st.write(f"**p值**: {p_value:.4f}")
        
        # 检验结论
        if p_value < alpha:
            st.success(f"在显著性水平 α={alpha} 下，拒绝原假设。")
            if alt_hypothesis == "双尾":
                st.write(f"结论：{group1} 组和 {group2} 组在 {test_var} 上存在显著差异。")
            elif alt_hypothesis == "左尾":
                st.write(f"结论：{group1} 组的 {test_var} 显著小于 {group2} 组。")
            else:
                st.write(f"结论：{group1} 组的 {test_var} 显著大于 {group2} 组。")
        else:
            st.info(f"在显著性水平 α={alpha} 下，未能拒绝原假设。")
            if alt_hypothesis == "双尾":
                st.write(f"结论：无足够证据表明 {group1} 组和 {group2} 组在 {test_var} 上存在显著差异。")
            elif alt_hypothesis == "左尾":
                st.write(f"结论：无足够证据表明 {group1} 组的 {test_var} 显著小于 {group2} 组。")
            else:
                st.write(f"结论：无足够证据表明 {group1} 组的 {test_var} 显著大于 {group2} 组。")
    
    # 在分析图表标签页显示图表
    with result_tab2:
        st.subheader("两组数据分布比较")
        
        # 箱线图比较
        fig, ax = plt.subplots(figsize=(10, 6))
        data_for_boxplot = pd.DataFrame({
            group_var: [group1] * len(group1_data) + [group2] * len(group2_data),
            test_var: pd.concat([group1_data, group2_data]).values
        })
        sns.boxplot(x=group_var, y=test_var, data=data_for_boxplot, ax=ax)
        plt.title(f"{test_var} 在不同 {group_var} 组的分布")
        plt.grid(alpha=0.3)
        st.pyplot(fig)
        
        # 密度图比较
        fig, ax = plt.subplots(figsize=(10, 6))
        sns.kdeplot(group1_data, label=f"{group1}", ax=ax)
        sns.kdeplot(group2_data, label=f"{group2}", ax=ax)
        plt.axvline(x=group1_data.mean(), color='blue', linestyle='--', label=f'{group1} 均值')
        plt.axvline(x=group2_data.mean(), color='orange', linestyle='--', label=f'{group2} 均值')
        plt.title(f"{test_var} 在不同 {group_var} 组的密度分布")
        plt.xlabel(test_var)
        plt.ylabel("密度")
        plt.legend()
        plt.grid(alpha=0.3)
        st.pyplot(fig)
        
        # 绘制均值差异和置信区间
        fig, ax = plt.subplots(figsize=(10, 6))
        plt.errorbar(x=['均值差异'], y=[mean_diff], yerr=[[mean_diff-ci_lower], [ci_upper-mean_diff]], 
                    fmt='o', capsize=10, capthick=2, elinewidth=2)
        plt.axhline(y=0, color='red', linestyle='--', label='零差异')
        plt.title(f"均值差异及{(1-alpha)*100:.0f}%置信区间")
        plt.ylabel(f"{group1} - {group2} 的均值差异")
        plt.grid(alpha=0.3)
        plt.legend()
        st.pyplot(fig)
    
    # 在分析报告标签页显示报告
    with result_tab3:
        st.subheader("检验报告")
        
        st.markdown("""
        ## 独立样本t检验报告
        
        ### 检验概述
        独立样本t检验用于比较两个独立样本的均值是否有显著差异。
        
        ### 检验假设
        - 原假设 (H₀): 两组总体均值相等
        - 备择假设 (H₁): 根据选择的检验类型而定
        
        ### 检验条件
        1. 两组样本相互独立
        2. 两组样本均来自近似正态分布
        3. 在等方差假设下，两组总体方差应相等(可通过Levene检验评估)
        
        ### 检验结果
        """)
        
        st.write(f"**检验变量**: {test_var}")
        st.write(f"**分组变量**: {group_var}")
        st.write(f"**组1 ({group1})**: 样本量 = {len(group1_data)}, 均值 = {group1_data.mean():.4f}, 标准差 = {group1_data.std():.4f}")
        st.write(f"**组2 ({group2})**: 样本量 = {len(group2_data)}, 均值 = {group2_data.mean():.4f}, 标准差 = {group2_data.std():.4f}")
        st.write(f"**均值差异**: {mean_diff:.4f}")
        st.write(f"**{(1-alpha)*100:.0f}%置信区间**: [{ci_lower:.4f}, {ci_upper:.4f}]")
        st.write(f"**等方差假设**: {'是' if equal_var else '否'}")
        st.write(f"**检验方法**: {'Student t检验' if equal_var else 'Welch t检验'}")
        st.write(f"**备择假设类型**: {alt_hypothesis}")
        st.write(f"**t统计量**: {t_stat:.4f}")
        st.write(f"**自由度**: {df_t:.4f}")
        st.write(f"**p值**: {p_value:.4f}")
        st.write(f"**显著性水平**: {alpha}")
        
        # 额外信息：方差齐性检验
        st.write(f"**Levene方差齐性检验**: F={f_stat:.4f}, p={p_levene:.4f} "
                f"({'拒绝等方差假设' if p_levene < 0.05 else '未拒绝等方差假设'})")
        
        # 检验结论
        if p_value < alpha:
            st.success(f"**结论**: 在显著性水平 α={alpha} 下，拒绝原假设。")
            if alt_hypothesis == "双尾":
                st.write(f"数据提供了足够的证据表明 {group1} 组和 {group2} 组在 {test_var} 上存在显著差异。")
            elif alt_hypothesis == "左尾":
                st.write(f"数据提供了足够的证据表明 {group1} 组的 {test_var} 显著小于 {group2} 组。")
            else:
                st.write(f"数据提供了足够的证据表明 {group1} 组的 {test_var} 显著大于 {group2} 组。")
        else:
            st.info(f"**结论**: 在显著性水平 α={alpha} 下，未能拒绝原假设。")
            if alt_hypothesis == "双尾":
                st.write(f"无足够证据表明 {group1} 组和 {group2} 组在 {test_var} 上存在显著差异。")
            elif alt_hypothesis == "左尾":
                st.write(f"无足够证据表明 {group1} 组的 {test_var} 显著小于 {group2} 组。")
            else:
                st.write(f"无足够证据表明 {group1} 组的 {test_var} 显著大于 {group2} 组。")
        
        # 效应量
        st.write(f"**效应量(Cohen's d)**: {abs(cohen_d):.4f} "
                f"({'小' if abs(cohen_d) < 0.5 else '中等' if abs(cohen_d) < 0.8 else '大'})") 