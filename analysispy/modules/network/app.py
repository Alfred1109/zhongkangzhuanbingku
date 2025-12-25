#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
网络分析模块
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import networkx as nx
import plotly.graph_objects as go
from analysispy.utils import db, visualization
import community as community_louvain
import seaborn as sns

def run_app():
    """运行网络分析应用"""
    st.header("网络分析")
    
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
        
        # 选择网络类型
        network_type = st.selectbox(
            "选择网络类型",
            ["节点-边表示", "邻接矩阵"]
        )
        
        # 根据网络类型显示相应的参数配置
        if network_type == "节点-边表示":
            # 所有列
            all_columns = df.columns.tolist()
            
            # 选择源节点和目标节点列
            source_col = st.selectbox("源节点列", all_columns, index=0 if all_columns else None)
            target_col = st.selectbox("目标节点列", all_columns, 
                                  index=min(1, len(all_columns)-1) if len(all_columns) > 1 else None)
            
            # 可选：选择权重列
            weight_option = st.checkbox("使用边权重", value=True)
            weight_col = None
            if weight_option:
                num_columns = df.select_dtypes(include=['float', 'int']).columns.tolist()
                if num_columns:
                    weight_col = st.selectbox("权重列", num_columns)
                else:
                    st.warning("没有数值列可用作权重")
                    weight_option = False
            
            # 网络分析选项
            st.subheader("分析选项")
            
            analysis_options = st.multiselect(
                "选择分析指标",
                ["度中心性", "介数中心性", "接近中心性", "特征向量中心性", "社区检测"],
                default=["度中心性", "社区检测"]
            )
            
            # 可视化选项
            st.subheader("可视化选项")
            
            layout_type = st.selectbox(
                "布局算法", 
                ["spring", "kamada_kawai", "circular", "random", "shell"]
            )
            
            # 是否显示标签
            show_labels = st.checkbox("显示节点标签", value=True)
            
            # 是否根据中心性调整节点大小
            size_by_centrality = st.checkbox("根据度中心性调整节点大小", value=True)
            
            # 是否按社区着色
            color_by_community = st.checkbox("按社区着色节点", value=True)
            
            # 执行按钮
            if st.button("执行网络分析"):
                if source_col and target_col:
                    with right_col:
                        run_edge_list_analysis(
                            df, source_col, target_col, weight_col, 
                            analysis_options, layout_type, show_labels,
                            size_by_centrality, color_by_community
                        )
                else:
                    st.error("请选择源节点列和目标节点列")
                    
        elif network_type == "邻接矩阵":
            st.info("邻接矩阵分析功能正在开发中...")
    
    # 右侧结果区域
    with right_col:
        # 数据预览
        st.subheader("数据预览")
        if table_name:
            preview_data = df.head(10)
            st.dataframe(preview_data, use_container_width=True)
        
        # 创建结果标签页
        result_tab1, result_tab2, result_tab3 = st.tabs(["分析结果", "分析图表", "分析报告"])
        
        # 初始显示或显示分析结果
        if 'network_result' not in st.session_state:
            with result_tab1:
                st.info("请在左侧配置参数并执行分析")
            with result_tab2:
                st.info("网络图将显示在这里")
            with result_tab3:
                st.info("分析报告将显示在这里")
        else:
            # 如果已经有分析结果，显示结果
            run_edge_list_analysis(
                st.session_state.network_result['df'], 
                st.session_state.network_result['source_col'], 
                st.session_state.network_result['target_col'], 
                st.session_state.network_result['weight_col'],
                st.session_state.network_result['analysis_options'],
                st.session_state.network_result['layout_type'],
                st.session_state.network_result['show_labels'],
                st.session_state.network_result['size_by_centrality'],
                st.session_state.network_result['color_by_community'],
                result_tab1, result_tab2, result_tab3
            )


# 基于边列表的网络分析
def run_edge_list_analysis(df, source_col, target_col, weight_col, analysis_options, 
                         layout_type, show_labels, size_by_centrality, color_by_community,
                         result_tab1=None, result_tab2=None, result_tab3=None):
    """执行基于边列表的网络分析"""
    # 如果没有传入标签页，则使用当前上下文中的标签页
    if result_tab1 is None or result_tab2 is None or result_tab3 is None:
        # 保存分析参数到session_state
        st.session_state.network_result = {
            'df': df,
            'source_col': source_col,
            'target_col': target_col,
            'weight_col': weight_col,
            'analysis_options': analysis_options,
            'layout_type': layout_type,
            'show_labels': show_labels,
            'size_by_centrality': size_by_centrality,
            'color_by_community': color_by_community
        }
        # 刷新页面以使用已创建的标签页
        st.experimental_rerun()
        return
    
    # 准备数据
    edge_df = df[[source_col, target_col]].copy()
    
    # 添加权重列（如果指定）
    if weight_col:
        edge_df['weight'] = df[weight_col]
    
    # 创建网络图
    if weight_col:
        G = nx.from_pandas_edgelist(edge_df, source=source_col, target=target_col, edge_attr='weight')
    else:
        G = nx.from_pandas_edgelist(edge_df, source=source_col, target=target_col)
    
    # 基本网络统计
    with result_tab1:
        st.subheader("网络基本统计")
        
        st.write(f"**节点数**: {G.number_of_nodes()}")
        st.write(f"**边数**: {G.number_of_edges()}")
        st.write(f"**平均度**: {sum(dict(G.degree()).values()) / G.number_of_nodes():.4f}")
        
        # 检查是否为连通图
        is_connected = nx.is_connected(G)
        if is_connected:
            st.write(f"**网络是连通的**")
            st.write(f"**网络直径**: {nx.diameter(G)}")
            st.write(f"**平均最短路径长度**: {nx.average_shortest_path_length(G):.4f}")
        else:
            st.write(f"**网络不是连通的**")
            largest_cc = max(nx.connected_components(G), key=len)
            largest_cc_subgraph = G.subgraph(largest_cc).copy()
            st.write(f"**最大连通分量节点数**: {largest_cc_subgraph.number_of_nodes()} ({largest_cc_subgraph.number_of_nodes()/G.number_of_nodes():.1%})")
        
        st.write(f"**网络密度**: {nx.density(G):.4f}")
        
        # 计算并显示所选的中心性指标
        centrality_results = {}
        
        if "度中心性" in analysis_options:
            st.subheader("度中心性")
            degree_centrality = dict(G.degree())
            centrality_results["度中心性"] = degree_centrality
            
            # 转换为DataFrame并排序
            degree_df = pd.DataFrame({
                '节点': list(degree_centrality.keys()),
                '度中心性': list(degree_centrality.values())
            }).sort_values(by='度中心性', ascending=False)
            
            st.write("**度中心性排名** (前10名):")
            st.dataframe(degree_df.head(10))
            
            # 度分布
            st.write("**度分布**:")
            degree_counts = pd.Series(degree_centrality).value_counts().sort_index()
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.bar(degree_counts.index, degree_counts.values)
            ax.set_xlabel("度")
            ax.set_ylabel("节点数")
            ax.set_title("度分布")
            ax.grid(alpha=0.3)
            st.pyplot(fig)
        
        if "介数中心性" in analysis_options:
            st.subheader("介数中心性")
            # 如果网络较大，可能需要使用近似算法
            if G.number_of_nodes() > 500:
                st.info("网络较大，使用近似算法计算介数中心性...")
                betweenness_centrality = nx.approximation.betweenness_centrality(G)
            else:
                betweenness_centrality = nx.betweenness_centrality(G, weight='weight' if weight_col else None)
            
            centrality_results["介数中心性"] = betweenness_centrality
            
            # 转换为DataFrame并排序
            betweenness_df = pd.DataFrame({
                '节点': list(betweenness_centrality.keys()),
                '介数中心性': list(betweenness_centrality.values())
            }).sort_values(by='介数中心性', ascending=False)
            
            st.write("**介数中心性排名** (前10名):")
            st.dataframe(betweenness_df.head(10))
        
        if "接近中心性" in analysis_options:
            st.subheader("接近中心性")
            # 只在连通图上计算
            if is_connected:
                closeness_centrality = nx.closeness_centrality(G)
                centrality_results["接近中心性"] = closeness_centrality
                
                # 转换为DataFrame并排序
                closeness_df = pd.DataFrame({
                    '节点': list(closeness_centrality.keys()),
                    '接近中心性': list(closeness_centrality.values())
                }).sort_values(by='接近中心性', ascending=False)
                
                st.write("**接近中心性排名** (前10名):")
                st.dataframe(closeness_df.head(10))
            else:
                st.warning("接近中心性只能在连通图上计算。该网络不是连通的。")
        
        if "特征向量中心性" in analysis_options:
            st.subheader("特征向量中心性")
            eigenvector_centrality = nx.eigenvector_centrality_numpy(G, weight='weight' if weight_col else None)
            centrality_results["特征向量中心性"] = eigenvector_centrality
            
            # 转换为DataFrame并排序
            eigenvector_df = pd.DataFrame({
                '节点': list(eigenvector_centrality.keys()),
                '特征向量中心性': list(eigenvector_centrality.values())
            }).sort_values(by='特征向量中心性', ascending=False)
            
            st.write("**特征向量中心性排名** (前10名):")
            st.dataframe(eigenvector_df.head(10))
        
        if "社区检测" in analysis_options:
            st.subheader("社区检测")
            # 使用Louvain算法进行社区检测
            partition = community_louvain.best_partition(G)
            
            # 计算模块度
            modularity = community_louvain.modularity(partition, G)
            
            # 统计社区信息
            communities = {}
            for node, community_id in partition.items():
                if community_id not in communities:
                    communities[community_id] = []
                communities[community_id].append(node)
            
            st.write(f"**社区数量**: {len(communities)}")
            st.write(f"**模块度**: {modularity:.4f}")
            
            # 显示社区大小分布
            community_sizes = [len(members) for community_id, members in communities.items()]
            community_df = pd.DataFrame({
                '社区ID': list(communities.keys()),
                '节点数': community_sizes
            }).sort_values(by='节点数', ascending=False)
            
            st.write("**社区大小排名**:")
            st.dataframe(community_df)
            
            # 显示最大社区的成员
            largest_community_id = community_df.iloc[0]['社区ID']
            st.write(f"**最大社区 (ID: {largest_community_id}) 的节点** (前20个):")
            st.write(", ".join(map(str, communities[largest_community_id][:20])))
            if len(communities[largest_community_id]) > 20:
                st.write(f"... 以及另外 {len(communities[largest_community_id]) - 20} 个节点")
    
    # 图表标签页
    with result_tab2:
        st.subheader("网络可视化")
        
        # 创建网络布局
        if layout_type == "spring":
            pos = nx.spring_layout(G, seed=42)
        elif layout_type == "kamada_kawai":
            pos = nx.kamada_kawai_layout(G)
        elif layout_type == "circular":
            pos = nx.circular_layout(G)
        elif layout_type == "random":
            pos = nx.random_layout(G, seed=42)
        elif layout_type == "shell":
            pos = nx.shell_layout(G)
        else:
            pos = nx.spring_layout(G, seed=42)
        
        # 设置节点大小
        if size_by_centrality and "度中心性" in analysis_options:
            # 根据度中心性调整大小
            node_size = [centrality_results["度中心性"][node] * 100 for node in G.nodes()]
        else:
            node_size = 300
        
        # 设置节点颜色
        if color_by_community and "社区检测" in analysis_options:
            # 根据社区ID着色
            node_color = [partition[node] for node in G.nodes()]
            cmap = plt.cm.get_cmap("tab10", max(node_color) + 1)
        else:
            node_color = 'skyblue'
        
        # 绘制网络图 (Matplotlib)
        fig, ax = plt.subplots(figsize=(12, 10))
        
        # 绘制边
        nx.draw_networkx_edges(G, pos, alpha=0.3, ax=ax)
        
        # 绘制节点
        nx.draw_networkx_nodes(G, pos, node_size=node_size, node_color=node_color, cmap=cmap, ax=ax)
        
        # 绘制标签（如果启用）
        if show_labels:
            # 如果节点太多，只标注重要节点
            if G.number_of_nodes() > 50 and "度中心性" in analysis_options:
                # 找出度中心性排名前20的节点
                top_nodes = pd.Series(centrality_results["度中心性"]).sort_values(ascending=False).head(20).index
                label_dict = {node: node for node in top_nodes}
                nx.draw_networkx_labels(G, pos, labels=label_dict, font_size=10, ax=ax)
            else:
                nx.draw_networkx_labels(G, pos, font_size=10, ax=ax)
        
        plt.title("网络图")
        plt.axis('off')
        st.pyplot(fig)
        
        # 如果有中心性指标，绘制中心性分布图
        if centrality_results:
            st.subheader("中心性指标分布")
            
            # 合并所有中心性指标到一个DataFrame
            centrality_df = pd.DataFrame()
            for measure, values in centrality_results.items():
                centrality_df[measure] = pd.Series(values)
            
            # 绘制分布图
            fig, axes = plt.subplots(1, len(centrality_results), figsize=(5 * len(centrality_results), 5))
            
            if len(centrality_results) == 1:
                axes = [axes]  # 确保axes始终是可迭代的
                
            for i, (measure, values) in enumerate(centrality_results.items()):
                sns.histplot(list(values), kde=True, ax=axes[i])
                axes[i].set_title(f"{measure}分布")
                axes[i].set_xlabel(measure)
                axes[i].set_ylabel("频次")
                axes[i].grid(alpha=0.3)
            
            plt.tight_layout()
            st.pyplot(fig)
            
            # 如果有多个中心性指标，计算相关性
            if len(centrality_results) > 1:
                st.subheader("中心性指标相关性")
                
                # 计算相关系数矩阵
                corr_matrix = centrality_df.corr(method='spearman')
                
                # 绘制热力图
                fig, ax = plt.subplots(figsize=(8, 6))
                sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', vmin=-1, vmax=1, ax=ax)
                plt.title("中心性指标Spearman相关系数")
                st.pyplot(fig)
    
    # 报告标签页
    with result_tab3:
        st.subheader("网络分析报告")
        
        st.markdown("""
        ## 网络分析报告
        
        ### 分析概述
        社会网络分析是研究社会结构的一种方法，通过网络和图论分析个体(节点)之间的关系(边)。通过这种分析，我们可以理解网络中的连接模式、影响力分布和社区结构等。
        
        ### 网络基本信息
        """)
        
        st.write(f"**网络类型**: 基于边列表的网络")
        st.write(f"**节点列**: {source_col} (源), {target_col} (目标)")
        if weight_col:
            st.write(f"**权重列**: {weight_col}")
        else:
            st.write("**权重**: 无 (所有边权重相等)")
        
        st.write(f"**节点数**: {G.number_of_nodes()}")
        st.write(f"**边数**: {G.number_of_edges()}")
        st.write(f"**网络密度**: {nx.density(G):.4f} (0表示无连接，1表示完全连接)")
        
        if is_connected:
            st.write("**连通性**: 网络是连通的")
            st.write(f"**网络直径**: {nx.diameter(G)} (网络中任意两点间的最大距离)")
            st.write(f"**平均路径长度**: {nx.average_shortest_path_length(G):.4f} (网络中任意两点间的平均距离)")
        else:
            st.write("**连通性**: 网络不是连通的")
            largest_cc = max(nx.connected_components(G), key=len)
            largest_cc_subgraph = G.subgraph(largest_cc).copy()
            st.write(f"**连通分量数**: {nx.number_connected_components(G)}")
            st.write(f"**最大连通分量占比**: {largest_cc_subgraph.number_of_nodes()/G.number_of_nodes():.1%} ({largest_cc_subgraph.number_of_nodes()} 个节点)")
        
        if "度中心性" in analysis_options:
            st.write("### 重要节点识别")
            
            # 获取度中心性排名前10的节点
            top_degree_nodes = pd.Series(centrality_results["度中心性"]).sort_values(ascending=False).head(10)
            
            st.write("**度中心性最高的节点** (表示直接连接最多的节点):")
            for node, centrality in top_degree_nodes.items():
                st.write(f"- {node}: {centrality}")
            
            # 如果计算了其他中心性指标，也显示排名
            if "介数中心性" in analysis_options:
                top_betweenness_nodes = pd.Series(centrality_results["介数中心性"]).sort_values(ascending=False).head(5)
                st.write("**介数中心性最高的节点** (表示在网络中起桥梁作用的节点):")
                for node, centrality in top_betweenness_nodes.items():
                    st.write(f"- {node}: {centrality:.4f}")
            
            if "特征向量中心性" in analysis_options and "特征向量中心性" in centrality_results:
                top_eigenvector_nodes = pd.Series(centrality_results["特征向量中心性"]).sort_values(ascending=False).head(5)
                st.write("**特征向量中心性最高的节点** (表示连接到其他高中心性节点的节点):")
                for node, centrality in top_eigenvector_nodes.items():
                    st.write(f"- {node}: {centrality:.4f}")
        
        if "社区检测" in analysis_options:
            st.write("### 社区结构")
            
            st.write(f"**社区数量**: {len(communities)}")
            st.write(f"**模块度**: {modularity:.4f} (衡量网络划分为社区的质量，值越高表示社区结构越明显)")
            
            # 显示前3个最大社区
            st.write("**最大社区**:")
            for i, (comm_id, size) in enumerate(zip(community_df['社区ID'][:3], community_df['节点数'][:3])):
                st.write(f"社区 {comm_id}: {size} 个节点")
                if i == 0:  # 只为最大社区显示一些示例节点
                    example_nodes = communities[comm_id][:min(5, len(communities[comm_id]))]
                    st.write(f"  示例节点: {', '.join(map(str, example_nodes))}")
                    if len(communities[comm_id]) > 5:
                        st.write(f"  ... 以及其他 {len(communities[comm_id])-5} 个节点")
        
        st.write("### 分析结论")
        
        # 根据网络特点生成结论
        conclusions = []
        
        # 网络密度结论
        density = nx.density(G)
        if density < 0.05:
            conclusions.append("网络密度较低，表明节点间的连接较为稀疏。")
        elif density > 0.3:
            conclusions.append("网络密度较高，表明节点间的连接较为密集。")
        
        # 连通性结论
        if is_connected:
            conclusions.append("网络是连通的，表明所有节点间都存在直接或间接的连接路径。")
        else:
            largest_cc = max(nx.connected_components(G), key=len)
            largest_cc_ratio = len(largest_cc) / G.number_of_nodes()
            if largest_cc_ratio > 0.9:
                conclusions.append(f"网络虽然不是完全连通的，但有一个包含大多数节点({largest_cc_ratio:.1%})的主要连通分量。")
            else:
                conclusions.append(f"网络分散成多个不连通的子网络，最大的连通分量仅包含{largest_cc_ratio:.1%}的节点。")
        
        # 中心性结论
        if "度中心性" in analysis_options:
            degree_values = list(centrality_results["度中心性"].values())
            degree_std = np.std(degree_values)
            degree_mean = np.mean(degree_values)
            degree_cv = degree_std / degree_mean if degree_mean > 0 else 0
            
            if degree_cv > 1:
                conclusions.append("网络中节点的度分布差异较大，表明存在少数具有显著高连接度的'枢纽'节点。")
            else:
                conclusions.append("网络中节点的度分布较为均匀，大多数节点具有相似的连接数量。")
        
        # 社区结论
        if "社区检测" in analysis_options:
            if modularity > 0.3:
                conclusions.append(f"网络具有明显的社区结构(模块度={modularity:.2f})，可以清晰地划分为{len(communities)}个相对独立的社区。")
            elif modularity > 0.1:
                conclusions.append(f"网络具有一定的社区结构(模块度={modularity:.2f})，但社区之间的边界不是非常明显。")
            else:
                conclusions.append(f"网络的社区结构不明显(模块度={modularity:.2f})，节点之间的连接较为均匀。")
        
        # 输出所有结论
        for conclusion in conclusions:
            st.write(f"- {conclusion}")
        
        # 可能的应用建议
        st.write("### 应用建议")
        
        if "度中心性" in analysis_options:
            st.write("**基于节点重要性的建议**:")
            st.write("- 可以关注度中心性最高的节点，它们在网络中具有最多的直接连接，对信息传播或影响力扩散至关重要。")
        
        if "介数中心性" in analysis_options:
            st.write("- 介数中心性高的节点处于网络的\"桥梁\"位置，控制着不同群体间的信息流动，可作为跨群体沟通的关键节点。")
        
        if "社区检测" in analysis_options:
            st.write("**基于社区结构的建议**:")
            st.write("- 可以针对不同社区采取差异化策略，每个社区可能代表具有相似特征或紧密联系的节点群体。")
            if len(communities) > 2:
                st.write("- 关注社区之间的连接节点，它们可能是促进不同群体间交流的关键。")
        
        st.info("注意：网络分析结果的解释和应用应结合具体领域知识和研究问题，以上建议仅供参考。") 