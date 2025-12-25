import os
import csv
import json
from flask import jsonify, current_app

def load_pinyin_map():
    """
    从CSV文件加载汉字拼音首字母映射表
    返回一个字典，键为汉字，值为拼音首字母
    """
    pinyin_map = {}
    csv_path = os.path.join('static', 'data', 'pinyin_map.csv')
    
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader)  # 跳过表头
            for row in reader:
                if len(row) >= 2:
                    char, initial = row
                    pinyin_map[char] = initial
    except Exception as e:
        print(f"加载拼音映射表出错: {e}")
        # 如果加载失败，返回一个空字典
        return {}
    
    return pinyin_map

def get_pinyin_map_json():
    """
    获取汉字拼音首字母映射表的JSON格式
    """
    pinyin_map = load_pinyin_map()
    return json.dumps(pinyin_map, ensure_ascii=False)

def get_pinyin_initial(char, default='Z'):
    """
    获取单个汉字的拼音首字母
    如果找不到对应的拼音首字母，返回默认值
    """
    pinyin_map = load_pinyin_map()
    return pinyin_map.get(char, default)

def get_pinyin_initials(text, default='Z'):
    """
    获取文本中所有汉字的拼音首字母
    非汉字字符会被忽略
    """
    result = ''
    pinyin_map = load_pinyin_map()
    
    for char in text:
        if '\u4e00' <= char <= '\u9fa5':  # 判断是否为汉字
            result += pinyin_map.get(char, default)
        elif 'a' <= char.lower() <= 'z':  # 如果是英文字母，保留（转为大写）
            result += char.upper()
        # 忽略其他字符
    
    return result 