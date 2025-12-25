"""
Excel文件水印处理器 - 针对Excel格式的水印方案
支持在Excel文件中嵌入不可见的水印信息
"""
import os
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
import base64
import json

class ExcelWatermarkProcessor:
    """Excel文件水印处理器"""
    
    def __init__(self):
        self.namespace = {
            'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
            'cp': 'http://schemas.openxmlformats.org/package/2006/metadata/core-properties',
            'dc': 'http://purl.org/dc/elements/1.1/',
            'dcterms': 'http://purl.org/dc/terms/',
            'dcmitype': 'http://purl.org/dc/dcmitype/',
            'xsi': 'http://www.w3.org/2001/XMLSchema-instance'
        }
    
    def embed_watermark(self, input_path, output_path, watermark_text, password=None):
        """
        在Excel文件中嵌入水印
        使用文档属性和隐藏工作表的方式
        """
        try:
            # 复制原文件到临时目录
            with tempfile.TemporaryDirectory() as temp_dir:
                # 解压Excel文件（Excel文件本质上是ZIP格式）
                extract_dir = os.path.join(temp_dir, 'excel_content')
                with zipfile.ZipFile(input_path, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir)
                
                # 在文档属性中嵌入水印信息
                self._embed_in_properties(extract_dir, watermark_text, password)
                
                # 在隐藏工作表中嵌入水印信息
                self._embed_in_hidden_sheet(extract_dir, watermark_text, password)
                
                # 重新打包为Excel文件
                with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zip_ref:
                    for root, dirs, files in os.walk(extract_dir):
                        for file in files:
                            file_path = os.path.join(root, file)
                            arcname = os.path.relpath(file_path, extract_dir)
                            zip_ref.write(file_path, arcname)
                
                return True
                
        except Exception as e:
            print(f"Excel水印嵌入失败: {str(e)}")
            return False
    
    def _embed_in_properties(self, extract_dir, watermark_text, password):
        """在文档属性中嵌入水印"""
        core_props_path = os.path.join(extract_dir, 'docProps', 'core.xml')
        
        if os.path.exists(core_props_path):
            # 读取核心属性文件
            tree = ET.parse(core_props_path)
            root = tree.getroot()
            
            # 创建水印数据
            watermark_data = {
                'text': watermark_text,
                'timestamp': datetime.now().isoformat(),
                'protected': bool(password)
            }
            
            if password:
                # 简单的编码处理（实际项目中应使用更安全的加密）
                encoded_data = base64.b64encode(json.dumps(watermark_data).encode()).decode()
            else:
                encoded_data = base64.b64encode(json.dumps(watermark_data).encode()).decode()
            
            # 在描述字段中嵌入水印（用户不容易察觉）
            description_elem = root.find('.//dc:description', self.namespace)
            if description_elem is None:
                description_elem = ET.SubElement(root, f'{{{self.namespace["dc"]}}}description')
            
            # 将水印数据作为描述的一部分
            original_desc = description_elem.text or ""
            description_elem.text = f"{original_desc}\u200B{encoded_data}\u200B"  # 使用零宽字符隐藏
            
            # 保存修改
            tree.write(core_props_path, encoding='utf-8', xml_declaration=True)
    
    def _embed_in_hidden_sheet(self, extract_dir, watermark_text, password):
        """在隐藏工作表中嵌入水印"""
        try:
            workbook_path = os.path.join(extract_dir, 'xl', 'workbook.xml')
            
            if os.path.exists(workbook_path):
                tree = ET.parse(workbook_path)
                root = tree.getroot()
                
                # 查找sheets节点
                sheets_elem = root.find('.//sheets')
                if sheets_elem is not None:
                    # 创建隐藏工作表
                    sheet_count = len(sheets_elem) + 1
                    hidden_sheet = ET.SubElement(sheets_elem, 'sheet')
                    hidden_sheet.set('name', 'Metadata')
                    hidden_sheet.set('sheetId', str(sheet_count))
                    hidden_sheet.set('state', 'veryHidden')  # 完全隐藏
                    hidden_sheet.set('r:id', f'rId{sheet_count}')
                    
                    # 保存工作簿文件
                    tree.write(workbook_path, encoding='utf-8', xml_declaration=True)
                    
                    # 创建隐藏工作表的内容
                    self._create_hidden_sheet_content(extract_dir, sheet_count, watermark_text, password)
                    
        except Exception as e:
            print(f"创建隐藏工作表失败: {str(e)}")
    
    def _create_hidden_sheet_content(self, extract_dir, sheet_id, watermark_text, password):
        """创建隐藏工作表的内容"""
        try:
            # 创建工作表文件
            sheet_path = os.path.join(extract_dir, 'xl', 'worksheets', f'sheet{sheet_id}.xml')
            os.makedirs(os.path.dirname(sheet_path), exist_ok=True)
            
            # 创建工作表XML结构
            worksheet = ET.Element('worksheet')
            worksheet.set('xmlns', 'http://schemas.openxmlformats.org/spreadsheetml/2006/main')
            
            # 创建sheetData
            sheet_data = ET.SubElement(worksheet, 'sheetData')
            
            # 在第一行嵌入水印数据
            row = ET.SubElement(sheet_data, 'row')
            row.set('r', '1')
            
            cell = ET.SubElement(row, 'c')
            cell.set('r', 'A1')
            cell.set('t', 'inlineStr')
            
            inline_str = ET.SubElement(cell, 'is')
            text_elem = ET.SubElement(inline_str, 't')
            
            # 创建水印数据
            watermark_data = {
                'source': watermark_text,
                'timestamp': datetime.now().isoformat(),
                'protection': 'password' if password else 'none'
            }
            
            encoded_data = base64.b64encode(json.dumps(watermark_data).encode()).decode()
            text_elem.text = f"WATERMARK:{encoded_data}"
            
            # 写入文件
            tree = ET.ElementTree(worksheet)
            tree.write(sheet_path, encoding='utf-8', xml_declaration=True)
            
            # 更新关系文件
            self._update_relationships(extract_dir, sheet_id)
            
        except Exception as e:
            print(f"创建工作表内容失败: {str(e)}")
    
    def _update_relationships(self, extract_dir, sheet_id):
        """更新关系文件"""
        try:
            rels_path = os.path.join(extract_dir, 'xl', '_rels', 'workbook.xml.rels')
            
            if os.path.exists(rels_path):
                tree = ET.parse(rels_path)
                root = tree.getroot()
                
                # 添加新的关系
                relationship = ET.SubElement(root, 'Relationship')
                relationship.set('Id', f'rId{sheet_id}')
                relationship.set('Type', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet')
                relationship.set('Target', f'worksheets/sheet{sheet_id}.xml')
                
                tree.write(rels_path, encoding='utf-8', xml_declaration=True)
                
        except Exception as e:
            print(f"更新关系文件失败: {str(e)}")
    
    def extract_watermark(self, input_path, password=None):
        """从Excel文件中提取水印"""
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                # 解压Excel文件
                extract_dir = os.path.join(temp_dir, 'excel_content')
                with zipfile.ZipFile(input_path, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir)
                
                # 从文档属性中提取水印
                watermark_from_props = self._extract_from_properties(extract_dir, password)
                if watermark_from_props:
                    return watermark_from_props
                
                # 从隐藏工作表中提取水印
                watermark_from_sheet = self._extract_from_hidden_sheet(extract_dir, password)
                if watermark_from_sheet:
                    return watermark_from_sheet
                
                return None
                
        except Exception as e:
            print(f"Excel水印提取失败: {str(e)}")
            return None
    
    def _extract_from_properties(self, extract_dir, password):
        """从文档属性中提取水印"""
        try:
            core_props_path = os.path.join(extract_dir, 'docProps', 'core.xml')
            
            if os.path.exists(core_props_path):
                tree = ET.parse(core_props_path)
                root = tree.getroot()
                
                description_elem = root.find('.//dc:description', self.namespace)
                if description_elem is not None and description_elem.text:
                    text = description_elem.text
                    
                    # 查找零宽字符包围的水印数据
                    if '\u200B' in text:
                        parts = text.split('\u200B')
                        if len(parts) >= 3:
                            encoded_data = parts[1]
                            try:
                                decoded_data = base64.b64decode(encoded_data).decode()
                                watermark_data = json.loads(decoded_data)
                                return watermark_data.get('text', '')
                            except:
                                pass
            
            return None
            
        except Exception as e:
            print(f"从属性提取水印失败: {str(e)}")
            return None
    
    def _extract_from_hidden_sheet(self, extract_dir, password):
        """从隐藏工作表中提取水印"""
        try:
            # 查找所有工作表文件
            worksheets_dir = os.path.join(extract_dir, 'xl', 'worksheets')
            if not os.path.exists(worksheets_dir):
                return None
            
            for filename in os.listdir(worksheets_dir):
                if filename.endswith('.xml'):
                    sheet_path = os.path.join(worksheets_dir, filename)
                    tree = ET.parse(sheet_path)
                    root = tree.getroot()
                    
                    # 查找包含水印的单元格
                    for cell in root.findall('.//c[@r="A1"]'):
                        text_elem = cell.find('.//t')
                        if text_elem is not None and text_elem.text:
                            if text_elem.text.startswith('WATERMARK:'):
                                encoded_data = text_elem.text[10:]  # 去掉"WATERMARK:"前缀
                                try:
                                    decoded_data = base64.b64decode(encoded_data).decode()
                                    watermark_data = json.loads(decoded_data)
                                    return watermark_data.get('source', '')
                                except:
                                    pass
            
            return None
            
        except Exception as e:
            print(f"从工作表提取水印失败: {str(e)}")
            return None


def process_excel_watermark(input_path, output_path, watermark_text, password=None):
    """Excel水印处理的便捷函数"""
    processor = ExcelWatermarkProcessor()
    return processor.embed_watermark(input_path, output_path, watermark_text, password)

def extract_excel_watermark(input_path, password=None):
    """Excel水印提取的便捷函数"""
    processor = ExcelWatermarkProcessor()
    return processor.extract_watermark(input_path, password) 