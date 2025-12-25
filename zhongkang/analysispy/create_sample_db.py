def generate_social_network(conn, num_nodes=500, avg_connections=10):
    """生成社交网络数据"""
    cursor = conn.cursor()
    
    # 清空现有数据
    cursor.execute("DELETE FROM network_attributes")
    cursor.execute("DELETE FROM social_network")
    
    # 生成节点属性
    node_attributes = []
    occupations = ['学生', '教师', '工程师', '医生', '销售', '经理', '艺术家', '作家', '程序员', '设计师', '银行家', '律师']
    income_levels = ['低', '中低', '中', '中高', '高']
    education_levels = ['初中', '高中', '大专', '本科', '硕士', '博士']
    locations = ['北京', '上海', '广州', '深圳', '杭州', '成都', '武汉', '西安', '南京', '重庆']
    
    for i in range(1, num_nodes + 1):
        age = np.random.randint(18, 70)
        gender = np.random.choice(['男', '女'])
        occupation = np.random.choice(occupations)
        income_level = np.random.choice(income_levels, p=[0.1, 0.2, 0.4, 0.2, 0.1])
        education_level = np.random.choice(education_levels, p=[0.05, 0.1, 0.25, 0.4, 0.15, 0.05])
        location = np.random.choice(locations)
        
        node = (
            i,  # person_id
            age,
            gender,
            occupation,
            income_level,
            education_level,
            location
        )
        node_attributes.append(node)
    
    # 批量插入节点数据
    try:
        cursor.executemany(
            """
            INSERT INTO network_attributes (
                person_id, age, gender, occupation, 
                income_level, education_level, location
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, 
            node_attributes
        )
    except sqlite3.Error as e:
        print(f"插入网络节点数据时出错: {e}")
        conn.rollback()
        return
    
    # 生成边数据 (社交关系)
    edge_records = []
    link_id = 1
    relationship_types = ['朋友', '家人', '同事', '熟人', '同学']
    
    # 生成大约 num_nodes * avg_connections / 2 条边 (因为每条边连接两个节点)
    target_edges = int(num_nodes * avg_connections / 2)
    
    # 使用优先连接模型：新边倾向于连接到已有更多连接的节点
    # 先创建一个初始的随机网络
    connections_count = {i: 0 for i in range(1, num_nodes + 1)}
    edges_set = set()
    
    # 先随机生成一些边, 确保网络连通
    for i in range(1, num_nodes):
        person_a = i
        person_b = i + 1
        
        # 记录这条边
        edge_key = tuple(sorted([person_a, person_b]))
        edges_set.add(edge_key)
        
        # 更新连接计数
        connections_count[person_a] += 1
        connections_count[person_b] += 1
        
        # 生成关系数据
        relationship = np.random.choice(relationship_types)
        strength = np.random.randint(1, 11)  # 1-10的关系强度
        days_ago = np.random.randint(0, 365 * 5)  # 最多5年前建立连接
        date_connected = (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')
        
        edge = (
            link_id,
            person_a,
            person_b,
            relationship,
            strength,
            date_connected
        )
        edge_records.append(edge)
        link_id += 1
    
    # 使用优先连接模型生成剩余的边
    attempts = 0
    max_attempts = target_edges * 10  # 防止无限循环
    
    while len(edge_records) < target_edges and attempts < max_attempts:
        attempts += 1
        # 基于现有连接数选择person_a
        total_connections = sum(connections_count.values())
        if total_connections == 0:
            # 如果还没有连接，随机选择
            person_a = np.random.randint(1, num_nodes + 1)
        else:
            # 按连接数的概率选择
            probs = [connections_count[i] / total_connections for i in range(1, num_nodes + 1)]
            try:
                person_a = np.random.choice(range(1, num_nodes + 1), p=probs)
            except ValueError as e:
                print(f"选择节点A时出错: {e}")
                # 确保概率总和为1
                if abs(sum(probs) - 1.0) > 1e-10:
                    print(f"概率总和不为1: {sum(probs)}")
                    # 归一化概率
                    probs = [p/sum(probs) for p in probs]
                person_a = np.random.randint(1, num_nodes + 1)  # 出错时随机选择
        
        # 随机选择person_b
        candidates = [i for i in range(1, num_nodes + 1) if i != person_a]
        if not candidates:
            continue
        person_b = np.random.choice(candidates)
        
        # 确保这条边之前没有添加过
        edge_key = tuple(sorted([person_a, person_b]))
        if edge_key in edges_set:
            continue
            
        edges_set.add(edge_key)
        
        # 更新连接计数
        connections_count[person_a] += 1
        connections_count[person_b] += 1
        
        # 确定关系类型 - 考虑属性相似性
        try:
            cursor.execute(
                """
                SELECT n1.occupation, n1.location, n1.education_level, n1.age,
                       n2.occupation, n2.location, n2.education_level, n2.age
                FROM network_attributes n1, network_attributes n2
                WHERE n1.person_id = ? AND n2.person_id = ?
                """,
                (person_a, person_b)
            )
            
            result = cursor.fetchone()
            if result is None:
                print(f"未找到节点属性: person_a={person_a}, person_b={person_b}")
                # 使用默认概率
                rel_probs = [0.25, 0.15, 0.2, 0.3, 0.1]  # 默认概率
            else:
                # 解包结果
                n1_occ, n1_loc, n1_edu, n1_age, n2_occ, n2_loc, n2_edu, n2_age = result
                
                # 根据属性相似性决定关系类型概率
                if n1_occ == n2_occ:
                    rel_probs = [0.3, 0.05, 0.5, 0.1, 0.05]  # 同事概率高
                elif n1_loc == n2_loc:
                    rel_probs = [0.4, 0.1, 0.2, 0.2, 0.1]  # 朋友概率高
                elif abs(n1_age - n2_age) <= 5 and n1_edu == n2_edu:
                    rel_probs = [0.3, 0.05, 0.15, 0.1, 0.4]  # 同学概率高
                elif abs(n1_age - n2_age) >= 25:
                    rel_probs = [0.2, 0.4, 0.1, 0.2, 0.1]  # 家人概率高
                else:
                    rel_probs = [0.25, 0.15, 0.2, 0.3, 0.1]  # 默认概率
        except Exception as e:
            print(f"查询节点属性时出错: {e}")
            rel_probs = [0.25, 0.15, 0.2, 0.3, 0.1]  # 默认概率
            
        relationship = np.random.choice(relationship_types, p=rel_probs)
        
        # 关系强度 - 家人和好友通常较强
        if relationship in ['家人', '朋友']:
            strength = np.random.randint(5, 11)  # 5-10
        else:
            strength = np.random.randint(1, 6)  # 1-5
            
        # 连接日期
        days_ago = np.random.randint(0, 365 * 5)  # 最多5年前建立连接
        date_connected = (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')
        
        edge = (
            link_id,
            person_a,
            person_b,
            relationship,
            strength,
            date_connected
        )
        edge_records.append(edge)
        link_id += 1
    
    # 批量插入边数据
    try:
        cursor.executemany(
            """
            INSERT INTO social_network (
                link_id, person_a, person_b, relationship, 
                strength, date_connected
            ) VALUES (?, ?, ?, ?, ?, ?)
            """, 
            edge_records
        )
        conn.commit()
        print(f"成功生成 {len(node_attributes)} 个节点和 {len(edge_records)} 条边的社交网络数据")
    except sqlite3.Error as e:
        print(f"插入社交网络边数据时出错: {e}")
        conn.rollback() 