#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
创建示例SQLite数据库，用于数据分析平台测试
包含多个数据集，涵盖各类分析场景
"""

import os
import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# 创建保存数据库的目录
os.makedirs('data/db', exist_ok=True)
DB_PATH = 'data/db/sample_data.db'

def create_connection():
    """创建到SQLite数据库的连接"""
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        print(f"成功连接到SQLite数据库: {DB_PATH}")
    except sqlite3.Error as e:
        print(f"连接数据库时发生错误: {e}")
    return conn

def create_tables(conn):
    """创建数据表"""
    cursor = conn.cursor()
    tables = [
        # 1. 患者基本数据 - 用于描述统计和基本分析
        """
        CREATE TABLE IF NOT EXISTS patients (
            patient_id INTEGER PRIMARY KEY,
            age INTEGER,
            gender TEXT,
            height REAL,
            weight REAL,
            bmi REAL,
            blood_type TEXT,
            smoking TEXT,
            alcohol TEXT,
            diabetes INTEGER,
            hypertension INTEGER,
            heart_disease INTEGER,
            income REAL,
            education TEXT,
            region TEXT
        )
        """,
        
        # 2. 医疗检查数据 - 用于相关性分析和回归分析
        """
        CREATE TABLE IF NOT EXISTS medical_tests (
            test_id INTEGER PRIMARY KEY,
            patient_id INTEGER,
            test_date TEXT,
            glucose REAL,
            cholesterol REAL,
            hdl REAL, 
            ldl REAL,
            triglycerides REAL,
            systolic_bp REAL,
            diastolic_bp REAL,
            heart_rate REAL,
            respiratory_rate REAL,
            temperature REAL,
            oxygen_saturation REAL,
            doctor_id INTEGER,
            FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
        )
        """,
        
        # 3. 生存数据 - 用于生存分析
        """
        CREATE TABLE IF NOT EXISTS survival_data (
            record_id INTEGER PRIMARY KEY,
            patient_id INTEGER,
            start_date TEXT,
            end_date TEXT,
            event INTEGER,  -- 1表示事件发生，0表示截尾
            treatment TEXT,
            dosage REAL,
            stage TEXT,
            comorbidity_score INTEGER,
            FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
        )
        """,
        
        # 4. 临床试验数据 - 用于假设检验和因果推断
        """
        CREATE TABLE IF NOT EXISTS clinical_trials (
            trial_id INTEGER PRIMARY KEY,
            patient_id INTEGER,
            group_name TEXT,  -- 'treatment' 或 'control'
            treatment_start TEXT,
            treatment_end TEXT,
            baseline_measure REAL,
            outcome_measure REAL,
            side_effect INTEGER,  -- 1表示有副作用，0表示无
            compliance REAL,  -- 依从性评分0-100
            doctor_id INTEGER,  -- 可用作工具变量
            hospital_id INTEGER,
            FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
        )
        """,
        
        # 5. 社交网络数据 - 用于网络分析
        """
        CREATE TABLE IF NOT EXISTS social_network (
            link_id INTEGER PRIMARY KEY,
            person_a INTEGER,
            person_b INTEGER,
            relationship TEXT,  -- 'friend', 'family', 'colleague'等
            strength REAL,  -- 关系强度1-10
            date_connected TEXT
        )
        """,
        
        # 6. 社交网络人员属性 - 配合网络分析
        """
        CREATE TABLE IF NOT EXISTS network_attributes (
            person_id INTEGER PRIMARY KEY,
            age INTEGER,
            gender TEXT,
            occupation TEXT,
            income_level TEXT,
            education_level TEXT,
            location TEXT
        )
        """
    ]
    
    for table_sql in tables:
        cursor.execute(table_sql)
    conn.commit()
    print("成功创建所有数据表")

def generate_patients_data(conn, num_records=1000):
    """生成患者基本数据"""
    cursor = conn.cursor()
    
    # 清空现有数据
    cursor.execute("DELETE FROM patients")
    
    # 生成随机数据
    patients = []
    regions = ['东北', '华北', '华东', '华中', '华南', '西南', '西北']
    education_levels = ['初中', '高中', '大专', '本科', '硕士', '博士']
    blood_types = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
    smoking_status = ['从不', '已戒烟', '偶尔', '经常', '重度']
    alcohol_status = ['从不', '偶尔', '经常', '重度']
    
    for i in range(1, num_records + 1):
        age = np.random.randint(18, 85)
        gender = np.random.choice(['男', '女'])
        
        # 根据性别设置身高分布
        if gender == '男':
            height = np.random.normal(173, 7)
        else:
            height = np.random.normal(162, 6)
        
        # 根据身高设置合理的体重和BMI
        bmi = np.random.normal(24, 4)
        weight = bmi * (height/100)**2
        
        # 疾病状态 - 年龄越大患病几率越高
        age_factor = age / 100
        diabetes = np.random.choice([0, 1], p=[1 - age_factor*0.3, age_factor*0.3])
        hypertension = np.random.choice([0, 1], p=[1 - age_factor*0.4, age_factor*0.4])
        heart_disease = np.random.choice([0, 1], p=[1 - age_factor*0.25, age_factor*0.25])
        
        # 收入 - 与教育程度相关
        education = np.random.choice(education_levels, p=[0.1, 0.2, 0.3, 0.25, 0.1, 0.05])
        edu_index = education_levels.index(education)
        base_income = 3000 + edu_index * 2000
        income = np.random.normal(base_income, base_income * 0.2)
        
        patient = (
            i,  # patient_id
            age,
            gender,
            round(height, 1),
            round(weight, 1),
            round(bmi, 1),
            np.random.choice(blood_types),
            np.random.choice(smoking_status, p=[0.5, 0.1, 0.2, 0.1, 0.1]),
            np.random.choice(alcohol_status, p=[0.3, 0.4, 0.2, 0.1]),
            diabetes,
            hypertension,
            heart_disease,
            round(income, 2),
            education,
            np.random.choice(regions)
        )
        patients.append(patient)
    
    # 批量插入数据
    cursor.executemany(
        """
        INSERT INTO patients (
            patient_id, age, gender, height, weight, bmi, blood_type, 
            smoking, alcohol, diabetes, hypertension, heart_disease, 
            income, education, region
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, 
        patients
    )
    conn.commit()
    print(f"成功生成 {len(patients)} 条患者数据")

def generate_medical_tests(conn, num_tests=5000):
    """生成医疗测试数据"""
    cursor = conn.cursor()
    
    # 清空现有数据
    cursor.execute("DELETE FROM medical_tests")
    
    # 获取所有患者ID
    cursor.execute("SELECT id FROM patients")
    patients = cursor.fetchall()
    
    if not patients:
        print("错误：未找到患者数据，无法生成医疗测试数据")
        return
    
    print(f"找到 {len(patients)} 位患者，开始生成医疗测试数据...")
    
    tests = []
    test_types = {
        'Hemoglobin': {'unit': 'g/dL', 'ref_range': '13.5-17.5', 'min': 10.0, 'max': 20.0},
        'White Blood Cell': {'unit': '10^9/L', 'ref_range': '4.5-11.0', 'min': 2.0, 'max': 15.0},
        'Platelet Count': {'unit': '10^9/L', 'ref_range': '150-450', 'min': 100.0, 'max': 600.0},
        'Cholesterol': {'unit': 'mg/dL', 'ref_range': '<200', 'min': 120.0, 'max': 300.0},
        'Triglycerides': {'unit': 'mg/dL', 'ref_range': '<150', 'min': 50.0, 'max': 300.0},
        'Glucose': {'unit': 'mg/dL', 'ref_range': '70-100', 'min': 50.0, 'max': 200.0},
        'HbA1c': {'unit': '%', 'ref_range': '<5.7', 'min': 4.0, 'max': 10.0},
        'ALT': {'unit': 'U/L', 'ref_range': '7-55', 'min': 5.0, 'max': 100.0},
        'AST': {'unit': 'U/L', 'ref_range': '8-48', 'min': 5.0, 'max': 100.0},
        'Creatinine': {'unit': 'mg/dL', 'ref_range': '0.6-1.2', 'min': 0.5, 'max': 3.0},
        'eGFR': {'unit': 'mL/min', 'ref_range': '>60', 'min': 30.0, 'max': 120.0},
        'TSH': {'unit': 'mIU/L', 'ref_range': '0.4-4.0', 'min': 0.1, 'max': 10.0},
        'Vitamin D': {'unit': 'ng/mL', 'ref_range': '20-50', 'min': 10.0, 'max': 60.0},
        'Vitamin B12': {'unit': 'pg/mL', 'ref_range': '200-900', 'min': 100.0, 'max': 1000.0},
        'Ferritin': {'unit': 'ng/mL', 'ref_range': '20-250', 'min': 10.0, 'max': 500.0}
    }
    doctor_comments = [
        "Results within normal range.",
        "Slightly elevated. Monitor and recheck in 3 months.",
        "Below normal range. Consider supplementation.",
        "Significantly abnormal. Immediate follow-up required.",
        "Borderline results. Lifestyle modifications recommended.",
        "Consistent with previous results.",
        "Showing improvement from previous test.",
        "Values trending in wrong direction. Intervention needed.",
        "Recommend additional testing to confirm results.",
        "Consider referral to specialist."
    ]
    
    for i in range(num_tests):
        patient_tuple = random.choice(patients)
        patient_id = patient_tuple[0]
        
        # 随机选择测试类型
        test_type = random.choice(list(test_types.keys()))
        test_info = test_types[test_type]
        
        # 生成测试结果
        result_value = round(random.uniform(test_info['min'], test_info['max']), 2)
        
        # 判断是否异常
        if test_type == 'Cholesterol' or test_type == 'Triglycerides':
            is_abnormal = 1 if result_value > float(test_info['ref_range'].replace('<', '')) else 0
        elif test_type == 'eGFR':
            is_abnormal = 1 if result_value < float(test_info['ref_range'].replace('>', '')) else 0
        else:
            ref_min, ref_max = map(float, test_info['ref_range'].split('-'))
            is_abnormal = 1 if result_value < ref_min or result_value > ref_max else 0
        
        # 生成测试日期 (过去3年内)
        days_ago = random.randint(0, 365 * 3)
        test_date = (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')
        
        # 医生评论
        comment_weight = [0.4, 0.2, 0.1, 0.05, 0.1, 0.05, 0.05, 0.02, 0.02, 0.01]
        if is_abnormal:
            # 异常结果更可能有更严重的评论
            comment_weight = [0.05, 0.1, 0.1, 0.2, 0.15, 0.1, 0.1, 0.1, 0.05, 0.05]
        
        comment = random.choices(doctor_comments, weights=comment_weight, k=1)[0]
        
        # 创建测试记录
        test = (
            patient_id, 
            test_date,
            test_type,
            result_value,
            test_info['unit'],
            test_info['ref_range'],
            is_abnormal,
            comment
        )
        tests.append(test)
        
        # 每1000条插入一次
        if len(tests) >= 1000:
            try:
                cursor.executemany(
                    """
                    INSERT INTO medical_tests (
                        patient_id, test_date, test_type, result_value, 
                        result_unit, reference_range, is_abnormal, doctor_comments
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, 
                    tests
                )
                conn.commit()
                tests = []
            except sqlite3.Error as e:
                print(f"插入医疗测试数据时出错: {e}")
                conn.rollback()
    
    # 插入剩余的数据
    if tests:
        try:
            cursor.executemany(
                """
                INSERT INTO medical_tests (
                    patient_id, test_date, test_type, result_value, 
                    result_unit, reference_range, is_abnormal, doctor_comments
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, 
                tests
            )
            conn.commit()
        except sqlite3.Error as e:
            print(f"插入医疗测试数据时出错: {e}")
            conn.rollback()
    
    # 获取生成的记录数
    cursor.execute("SELECT COUNT(*) FROM medical_tests")
    count = cursor.fetchone()[0]
    print(f"成功生成 {count} 条医疗测试数据")

def generate_survival_data(conn, num_records=800):
    """生成生存分析数据"""
    cursor = conn.cursor()
    
    # 清空现有数据
    cursor.execute("DELETE FROM survival_data")
    
    # 获取所有患者ID
    cursor.execute("SELECT patient_id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    if not patient_ids:
        print("错误: 未找到患者数据")
        return
    
    # 生成随机数据
    survival_records = []
    treatments = ['A', 'B', 'C', 'Placebo']
    stages = ['I', 'II', 'III', 'IV']
    
    for i in range(1, num_records + 1):
        patient_id = np.random.choice(patient_ids)
        
        # 获取该患者的基本信息
        cursor.execute(
            "SELECT age, diabetes, hypertension, heart_disease FROM patients WHERE patient_id = ?", 
            (patient_id,)
        )
        patient_data = cursor.fetchone()
        if patient_data is None:
            print(f"警告: 未找到ID为{patient_id}的患者数据，跳过")
            continue
            
        age, diabetes, hypertension, heart_disease = patient_data
        
        # 计算并发症评分
        comorbidity_score = diabetes + hypertension + heart_disease
        comorbidity_score += np.random.randint(0, 3)  # 添加随机额外并发症
        
        # 生成疾病阶段 - 年龄和并发症影响
        stage_probs = [0.4, 0.3, 0.2, 0.1]
        if age > 60:
            stage_probs = [0.2, 0.3, 0.3, 0.2]
        if comorbidity_score >= 2:
            stage_probs = [0.1, 0.2, 0.4, 0.3]
            
        stage = np.random.choice(stages, p=stage_probs)
        
        # 治疗方案 - 随机分配
        treatment = np.random.choice(treatments)
        
        # 剂量 - 根据治疗方案和阶段
        if treatment == 'Placebo':
            dosage = 0
        else:
            base_dosage = {'A': 100, 'B': 250, 'C': 50}[treatment]
            stage_factor = {'I': 0.7, 'II': 1.0, 'III': 1.3, 'IV': 1.5}[stage]
            dosage = base_dosage * stage_factor * np.random.uniform(0.8, 1.2)
        
        # 开始日期 (过去1-5年)
        start_days_ago = np.random.randint(365, 365 * 5)
        start_date = (datetime.now() - timedelta(days=start_days_ago)).strftime('%Y-%m-%d')
        
        # 事件发生概率 - 受阶段、治疗、年龄和并发症影响
        event_prob = {'I': 0.2, 'II': 0.4, 'III': 0.6, 'IV': 0.8}[stage]
        if treatment != 'Placebo':
            event_prob *= 0.7  # 治疗降低事件概率
        if age > 70:
            event_prob *= 1.3  # 年龄大增加事件概率
        if comorbidity_score >= 2:
            event_prob *= 1.2  # 并发症增加事件概率
            
        event = np.random.choice([1, 0], p=[event_prob, 1-event_prob])
        
        # 结束日期
        if event:
            # 如果事件发生，结束日期是1天到2年后
            end_days = np.random.randint(1, 730)
            end_date = (datetime.now() - timedelta(days=start_days_ago - end_days)).strftime('%Y-%m-%d')
        else:
            # 如果未发生事件(截尾),结束日期是现在或因其他原因结束随访
            end_days = np.random.randint(0, start_days_ago)
            end_date = (datetime.now() - timedelta(days=end_days)).strftime('%Y-%m-%d')
        
        record = (
            i,  # record_id
            patient_id,
            start_date,
            end_date,
            event,
            treatment,
            round(dosage, 2),
            stage,
            comorbidity_score
        )
        survival_records.append(record)
    
    # 批量插入数据
    cursor.executemany(
        """
        INSERT INTO survival_data (
            record_id, patient_id, start_date, end_date, event, 
            treatment, dosage, stage, comorbidity_score
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, 
        survival_records
    )
    conn.commit()
    print(f"成功生成 {len(survival_records)} 条生存数据")

def generate_clinical_trials(conn, num_records=500):
    """生成临床试验数据"""
    cursor = conn.cursor()
    
    # 清空现有数据
    cursor.execute("DELETE FROM clinical_trials")
    
    # 获取所有患者ID
    cursor.execute("SELECT patient_id FROM patients")
    patient_ids_result = cursor.fetchall()
    
    if not patient_ids_result:
        print("错误: 未找到患者数据")
        return
        
    patient_ids = [row[0] for row in patient_ids_result]
    np.random.shuffle(patient_ids)  # 随机打乱顺序
    
    # 生成随机数据
    trial_records = []
    
    # 分配患者到治疗组和对照组
    half_point = len(patient_ids) // 2
    treatment_patients = patient_ids[:half_point]
    control_patients = patient_ids[half_point:len(patient_ids)]
    
    # 医生ID (1-20)
    doctors = list(range(1, 21))
    
    # 医院ID (1-5)
    hospitals = list(range(1, 6))
    
    # 为每个医生分配一个主要医院
    doctor_hospital = {}
    for doctor in doctors:
        # 80%的概率分配主要医院，20%的概率随机分配
        if np.random.random() < 0.8:
            doctor_hospital[doctor] = np.random.choice(hospitals)  # 固定医院
        else:
            doctor_hospital[doctor] = None  # 随机医院
    
    record_id = 1
    
    # 治疗组数据
    for patient_id in treatment_patients:
        # 获取该患者的基本信息
        cursor.execute(
            "SELECT age, gender FROM patients WHERE patient_id = ?", 
            (patient_id,)
        )
        patient_data = cursor.fetchone()
        if patient_data is None:
            print(f"警告: 未找到ID为{patient_id}的患者数据，跳过")
            continue
            
        age, gender = patient_data
        
        # 分配医生 - 随机分配
        doctor_id = np.random.choice(doctors)
        
        # 分配医院 - 根据医生的主要医院或随机
        if doctor_hospital[doctor_id] is not None:
            hospital_id = doctor_hospital[doctor_id]
        else:
            hospital_id = np.random.choice(hospitals)
        
        # 治疗开始和结束日期
        start_days_ago = np.random.randint(180, 730)  # 6个月到2年前开始
        treatment_duration = np.random.randint(30, 180)  # 1-6个月治疗时间
        treatment_start = (datetime.now() - timedelta(days=start_days_ago)).strftime('%Y-%m-%d')
        treatment_end = (datetime.now() - timedelta(days=start_days_ago - treatment_duration)).strftime('%Y-%m-%d')
        
        # 基线测量值 - 根据年龄和性别有略微不同
        baseline_measure = np.random.normal(10, 2)
        if age > 50:
            baseline_measure += 2
        if gender == '女':
            baseline_measure -= 1
            
        # 效果 - 治疗组有明显改善
        treatment_effect = np.random.normal(4, 1.5)
        outcome_measure = baseline_measure - treatment_effect
        
        # 副作用 - 30%的概率
        side_effect = np.random.choice([1, 0], p=[0.3, 0.7])
        
        # 依从性 - 正态分布，平均80%
        compliance = min(100, max(50, np.random.normal(80, 10)))
        
        trial = (
            record_id,
            patient_id,
            'treatment',
            treatment_start,
            treatment_end,
            round(baseline_measure, 2),
            round(outcome_measure, 2),
            side_effect,
            round(compliance, 1),
            doctor_id,
            hospital_id
        )
        trial_records.append(trial)
        record_id += 1
    
    # 对照组数据
    for patient_id in control_patients:
        # 获取该患者的基本信息
        cursor.execute(
            "SELECT age, gender FROM patients WHERE patient_id = ?", 
            (patient_id,)
        )
        patient_data = cursor.fetchone()
        if patient_data is None:
            print(f"警告: 未找到ID为{patient_id}的患者数据，跳过")
            continue
            
        age, gender = patient_data
        
        # 分配医生 - 随机分配
        doctor_id = np.random.choice(doctors)
        
        # 分配医院 - 根据医生的主要医院或随机
        if doctor_hospital[doctor_id] is not None:
            hospital_id = doctor_hospital[doctor_id]
        else:
            hospital_id = np.random.choice(hospitals)
        
        # 治疗开始和结束日期
        start_days_ago = np.random.randint(180, 730)  # 6个月到2年前开始
        treatment_duration = np.random.randint(30, 180)  # 1-6个月治疗时间
        treatment_start = (datetime.now() - timedelta(days=start_days_ago)).strftime('%Y-%m-%d')
        treatment_end = (datetime.now() - timedelta(days=start_days_ago - treatment_duration)).strftime('%Y-%m-%d')
        
        # 基线测量值 - 根据年龄和性别有略微不同
        baseline_measure = np.random.normal(10, 2)
        if age > 50:
            baseline_measure += 2
        if gender == '女':
            baseline_measure -= 1
            
        # 效果 - 对照组只有轻微改善(安慰剂效应)
        placebo_effect = np.random.normal(1, 1)
        outcome_measure = baseline_measure - placebo_effect
        
        # 副作用 - 10%的概率(低于治疗组)
        side_effect = np.random.choice([1, 0], p=[0.1, 0.9])
        
        # 依从性 - 正态分布，平均85%(略高于治疗组，因为没有副作用)
        compliance = min(100, max(60, np.random.normal(85, 8)))
        
        trial = (
            record_id,
            patient_id,
            'control',
            treatment_start,
            treatment_end,
            round(baseline_measure, 2),
            round(outcome_measure, 2),
            side_effect,
            round(compliance, 1),
            doctor_id,
            hospital_id
        )
        trial_records.append(trial)
        record_id += 1
    
    # 批量插入数据
    cursor.executemany(
        """
        INSERT INTO clinical_trials (
            trial_id, patient_id, group_name, treatment_start, 
            treatment_end, baseline_measure, outcome_measure, 
            side_effect, compliance, doctor_id, hospital_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, 
        trial_records
    )
    conn.commit()
    print(f"成功生成 {len(trial_records)} 条临床试验数据")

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
    cursor.executemany(
        """
        INSERT INTO network_attributes (
            person_id, age, gender, occupation, 
            income_level, education_level, location
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, 
        node_attributes
    )
    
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
            person_a = np.random.choice(range(1, num_nodes + 1), p=probs)
        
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
                # 找不到节点属性，使用默认概率
                rel_probs = [0.25, 0.15, 0.2, 0.3, 0.1]  # 默认概率
            else:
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

def main():
    """主函数：创建数据库和生成示例数据"""
    # 连接到数据库
    conn = create_connection()
    if conn is None:
        return
    
    try:
        # 创建表
        create_tables(conn)
        
        # 生成数据
        generate_patients_data(conn, num_records=1000)
        generate_medical_tests(conn, num_tests=5000)
        generate_survival_data(conn, num_records=800)
        generate_clinical_trials(conn, num_records=600)
        generate_social_network(conn, num_nodes=500, avg_connections=10)
        
        print("示例数据库创建完成！")
        
    except sqlite3.Error as e:
        print(f"数据库错误: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    main() 