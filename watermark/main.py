#!/usr/bin/env python3
"""
数字水印系统命令行工具

使用示例：
    python main.py embed image.jpg watermarked.jpg --watermark "版权信息" --password "123456"
    python main.py extract watermarked.jpg --password "123456"
"""
import argparse
import sys
import logging
from pathlib import Path
from watermark import WatermarkEngine

def setup_logging(verbose: bool = False):
    """设置日志"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

def embed_watermark(args):
    """嵌入水印命令"""
    try:
        # 检查输入文件
        if not Path(args.input).exists():
            print(f"错误：输入文件不存在 - {args.input}")
            return False
        
        # 创建水印引擎
        config = {
            'watermark': {
                'algorithm': args.algorithm,
                'strength': args.strength,
                'block_size': 8
            },
            'quality': {
                'compression_level': args.quality
            }
        }
        
        engine = WatermarkEngine(config)
        
        # 嵌入水印
        success = engine.embed_watermark(
            input_path=args.input,
            output_path=args.output,
            watermark_data=args.watermark,
            password=args.password
        )
        
        if success:
            print(f"✅ 水印嵌入成功！输出文件：{args.output}")
            
            # 显示文件信息
            if args.input.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff')):
                from watermark.processors.image_processor import ImageProcessor
                processor = ImageProcessor()
                info = processor.get_image_info(args.output)
                if info:
                    print(f"📊 图像信息：{info['width']}x{info['height']}, 水印容量：{info['watermark_capacity_bytes']}字节")
        else:
            print("❌ 水印嵌入失败！")
            
        return success
        
    except Exception as e:
        print(f"❌ 错误：{str(e)}")
        return False

def extract_watermark(args):
    """提取水印命令"""
    try:
        # 检查输入文件
        if not Path(args.input).exists():
            print(f"错误：输入文件不存在 - {args.input}")
            return False
        
        # 创建水印引擎
        config = {
            'watermark': {
                'algorithm': args.algorithm,
                'strength': 0.1,
                'block_size': 8
            }
        }
        
        engine = WatermarkEngine(config)
        
        # 提取水印
        watermark_data = engine.extract_watermark(
            input_path=args.input,
            password=args.password
        )
        
        if watermark_data:
            print("✅ 水印提取成功！")
            
            # 尝试解码为文本
            try:
                if isinstance(watermark_data, bytes):
                    text = watermark_data.decode('utf-8').rstrip('\x00')
                    print(f"💧 水印内容：{text}")
                else:
                    print(f"💧 水印内容：{watermark_data}")
                    
                # 保存到文件
                if args.output:
                    with open(args.output, 'wb') as f:
                        if isinstance(watermark_data, str):
                            f.write(watermark_data.encode('utf-8'))
                        else:
                            f.write(watermark_data)
                    print(f"💾 水印已保存到：{args.output}")
                    
            except UnicodeDecodeError:
                print(f"💧 水印内容（二进制）：{len(watermark_data)} 字节")
                if args.output:
                    with open(args.output, 'wb') as f:
                        f.write(watermark_data)
                    print(f"💾 水印已保存到：{args.output}")
        else:
            print("❌ 未检测到水印或密码错误！")
            
        return watermark_data is not None
        
    except Exception as e:
        print(f"❌ 错误：{str(e)}")
        return False

def list_formats():
    """列出支持的文件格式"""
    engine = WatermarkEngine()
    formats = engine.get_supported_formats()
    
    print("📁 支持的文件格式：")
    for file_type, extensions in formats.items():
        print(f"  {file_type.upper()}: {', '.join(extensions)}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="数字水印系统 - 支持图片、视频、PDF的鲁棒水印处理",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('-v', '--verbose', action='store_true', help='详细输出')
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 嵌入水印命令
    embed_parser = subparsers.add_parser('embed', help='嵌入水印')
    embed_parser.add_argument('input', help='输入文件路径')
    embed_parser.add_argument('output', help='输出文件路径')
    embed_parser.add_argument('-w', '--watermark', required=True, help='水印内容')
    embed_parser.add_argument('-p', '--password', help='加密密码')
    embed_parser.add_argument('-a', '--algorithm', choices=['DCT', 'DWT'], default='DCT', help='水印算法')
    embed_parser.add_argument('-s', '--strength', type=float, default=0.1, help='水印强度 (0.01-1.0)')
    embed_parser.add_argument('-q', '--quality', type=int, default=95, help='输出质量 (1-100)')
    
    # 提取水印命令
    extract_parser = subparsers.add_parser('extract', help='提取水印')
    extract_parser.add_argument('input', help='输入文件路径')
    extract_parser.add_argument('-p', '--password', help='解密密码')
    extract_parser.add_argument('-o', '--output', help='保存水印到文件')
    extract_parser.add_argument('-a', '--algorithm', choices=['DCT', 'DWT'], default='DCT', help='水印算法')
    
    # 列出格式命令
    subparsers.add_parser('formats', help='列出支持的文件格式')
    
    # 解析参数
    args = parser.parse_args()
    
    # 设置日志
    setup_logging(args.verbose)
    
    if not args.command:
        parser.print_help()
        return
    
    # 执行命令
    if args.command == 'embed':
        success = embed_watermark(args)
        sys.exit(0 if success else 1)
    elif args.command == 'extract':
        success = extract_watermark(args)
        sys.exit(0 if success else 1)
    elif args.command == 'formats':
        list_formats()
    else:
        parser.print_help()

if __name__ == '__main__':
    main() 