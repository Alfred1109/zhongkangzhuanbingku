#!/usr/bin/env python3
"""
数字水印系统Web界面

基于Flask的Web界面，提供浏览器访问的水印系统
"""
from flask import Flask, render_template, request, redirect, url_for, flash, send_file, jsonify
import os
import io
import base64
from pathlib import Path
from PIL import Image
import sys

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from watermark.core.watermark_engine import WatermarkEngine

# 创建Flask应用
app = Flask(__name__)
app.secret_key = 'watermark_secret_key_2024'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# 创建上传目录
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# 全局水印引擎
watermark_engine = None

def init_engine(algorithm='DCT', strength=0.1, quality=95):
    """初始化水印引擎"""
    global watermark_engine
    config = {
        'watermark': {
            'algorithm': algorithm,
            'strength': strength,
            'block_size': 8
        },
        'quality': {
            'compression_level': quality
        }
    }
    watermark_engine = WatermarkEngine(config)

# 初始化引擎
init_engine()

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/embed', methods=['GET', 'POST'])
def embed_watermark():
    """嵌入水印页面"""
    if request.method == 'POST':
        try:
            # 获取表单数据
            watermark_text = request.form.get('watermark_text', '')
            password = request.form.get('password', '')
            algorithm = request.form.get('algorithm', 'DCT')
            strength = float(request.form.get('strength', 0.1))
            quality = int(request.form.get('quality', 95))
            
            # 检查上传文件
            if 'file' not in request.files:
                flash('请选择文件', 'error')
                return redirect(request.url)
            
            file = request.files['file']
            if file.filename == '':
                flash('未选择文件', 'error')
                return redirect(request.url)
            
            if not watermark_text:
                flash('请输入水印内容', 'error')
                return redirect(request.url)
            
            # 保存上传文件
            # 确保filename不为None
            filename = file.filename if file.filename else "uploaded_file.jpg"
            input_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(input_path)
            
            # 生成输出文件名
            name, ext = os.path.splitext(filename)
            output_filename = f"{name}_watermarked{ext}"
            output_path = os.path.join(OUTPUT_FOLDER, output_filename)
            
            # 更新引擎配置
            init_engine(algorithm, strength, quality)
            
            # 检查水印引擎是否初始化成功
            if watermark_engine is None:
                flash('水印引擎初始化失败', 'error')
                return redirect(request.url)
            
            # 嵌入水印
            success = watermark_engine.embed_watermark(
                input_path=input_path,
                output_path=output_path,
                watermark_data=watermark_text,
                password=password if password else None
            )
            
            if success:
                flash(f'水印嵌入成功！文件已保存为 {output_filename}', 'success')
                return render_template('embed.html', 
                                     success=True, 
                                     output_file=output_filename,
                                     download_url=url_for('download_file', filename=output_filename))
            else:
                flash('水印嵌入失败', 'error')
                
        except Exception as e:
            flash(f'处理出错: {str(e)}', 'error')
    
    return render_template('embed.html')

@app.route('/extract', methods=['GET', 'POST'])
def extract_watermark():
    """提取水印页面"""
    if request.method == 'POST':
        try:
            # 获取表单数据
            password = request.form.get('password', '')
            algorithm = request.form.get('algorithm', 'DCT')
            
            # 检查上传文件
            if 'file' not in request.files:
                flash('请选择文件', 'error')
                return redirect(request.url)
            
            file = request.files['file']
            if file.filename == '':
                flash('未选择文件', 'error')
                return redirect(request.url)
            
            # 保存上传文件
            # 确保filename不为None
            filename = file.filename if file.filename else "uploaded_file.jpg"
            input_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(input_path)
            
            # 更新引擎配置
            init_engine(algorithm)
            
            # 检查水印引擎是否初始化成功
            if watermark_engine is None:
                flash('水印引擎初始化失败', 'error')
                return redirect(request.url)
            
            # 提取水印
            watermark_data = watermark_engine.extract_watermark(
                input_path=input_path,
                password=password if password else None
            )
            
            if watermark_data:
                # 检查返回的数据类型，并进行适当的处理
                if isinstance(watermark_data, bytes):
                    try:
                        text = watermark_data.decode('utf-8').rstrip('\x00')
                        flash(f'水印提取成功: {text}', 'success')
                        return render_template('extract.html', 
                                             success=True, 
                                             watermark_text=text)
                    except UnicodeDecodeError:
                        # 尝试GBK解码
                        try:
                            text = watermark_data.decode('gbk').rstrip('\x00')
                            flash(f'水印提取成功(GBK): {text}', 'success')
                            return render_template('extract.html', 
                                                 success=True, 
                                                 watermark_text=text)
                        except UnicodeDecodeError:
                            flash(f'提取到水印数据: {len(watermark_data)} 字节', 'success')
                            return render_template('extract.html', 
                                                 success=True, 
                                                 watermark_text=f'二进制数据 ({len(watermark_data)} 字节)')
                else:
                    flash(f'水印提取成功: {watermark_data}', 'success')
                    return render_template('extract.html', 
                                         success=True, 
                                         watermark_text=str(watermark_data))
            else:
                flash('未检测到水印或密码错误', 'error')
                
        except Exception as e:
            flash(f'处理出错: {str(e)}', 'error')
    
    return render_template('extract.html')

@app.route('/download/<filename>')
def download_file(filename):
    """下载文件"""
    file_path = os.path.join(OUTPUT_FOLDER, filename)
    if os.path.exists(file_path):
        return send_file(file_path, as_attachment=True)
    else:
        flash('文件不存在', 'error')
        return redirect(url_for('index'))

@app.route('/preview/<filename>')
def preview_file(filename):
    """预览图像"""
    file_path = os.path.join(UPLOAD_FOLDER, filename)
    if os.path.exists(file_path):
        try:
            # 只支持图像预览
            if filename.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff')):
                return send_file(file_path)
            else:
                return "不支持的文件类型预览", 400
        except Exception as e:
            return f"预览失败: {str(e)}", 500
    return "文件不存在", 404

@app.route('/api/formats')
def get_formats():
    """获取支持的文件格式API"""
    if watermark_engine is None:
        return jsonify({'error': '水印引擎未初始化'})
    formats = watermark_engine.get_supported_formats()
    return jsonify(formats)

def start_server(use_https=False):
    """启动Web服务器（默认HTTP，可选HTTPS）"""
    from pathlib import Path
    
    if use_https:
        # 检查SSL证书
        cert_file = Path('certs/cert.pem')
        key_file = Path('certs/key.pem')
        
        if cert_file.exists() and key_file.exists():
            # 使用HTTPS
            ssl_context = (str(cert_file), str(key_file))
            protocol = "https"
            security_icon = "🔒"
            print("🌐 数字水印系统Web界面启动中...")
            print(f"{security_icon} 安全HTTPS服务已启用")
            print(f"📱 访问地址: {protocol}://localhost:5000")
            print(f"🌍 网络访问: {protocol}://192.168.124.3:5000")
            print("🔧 支持功能: 水印嵌入、提取、预览")
            print("\n⚠️ 浏览器安全提示:")
            print("   - 首次访问会显示「不安全」警告")
            print("   - 请点击「高级」->「继续访问localhost」")
            print("   - 这是正常的自签名证书行为")
            
            app.run(debug=True, host='0.0.0.0', port=5000, ssl_context=ssl_context)
        else:
            print("❌ 未找到SSL证书，无法启用HTTPS")
            print("💡 生成证书命令: python web_gui.py --generate-cert")
            print("🔄 降级为HTTP模式...")
            use_https = False
    
    if not use_https:
        # 使用HTTP（默认模式）
        protocol = "http"
        security_icon = "🌐"
        print("🌐 数字水印系统Web界面启动中...")
        print(f"{security_icon} 使用HTTP服务（简单快速）")
        print(f"📱 访问地址: {protocol}://localhost:5000")
        print(f"🌍 网络访问: {protocol}://192.168.124.3:5000")
        print("🔧 支持功能: 水印嵌入、提取、预览")
        print(f"\n💡 可选功能:")
        print("   - 启用HTTPS: python web_gui.py --https")
        print("   - 生成证书: python web_gui.py --generate-cert")
        
        app.run(debug=True, host='0.0.0.0', port=5000)

def generate_ssl_cert():
    """生成SSL证书的简化版本"""
    import subprocess
    import os
    from pathlib import Path
    
    certs_dir = Path('certs')
    certs_dir.mkdir(exist_ok=True)
    
    cert_file = certs_dir / 'cert.pem' 
    key_file = certs_dir / 'key.pem'
    
    print("🔧 正在生成SSL证书...")
    
    try:
        # 生成私钥
        subprocess.run(['openssl', 'genrsa', '-out', str(key_file), '2048'], 
                      check=True, capture_output=True)
        
        # 生成自签名证书
        subprocess.run([
            'openssl', 'req', '-new', '-x509', '-key', str(key_file),
            '-out', str(cert_file), '-days', '365', '-subj',
            '/C=CN/ST=Beijing/L=Beijing/O=WatermarkSystem/CN=localhost'
        ], check=True, capture_output=True)
        
        print("✅ SSL证书生成成功!")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ SSL证书生成失败，请确保已安装OpenSSL")
        return False

if __name__ == '__main__':
    import sys
    
    # 默认使用HTTP
    use_https = False
    
    # 检查命令行参数
    if len(sys.argv) > 1:
        if sys.argv[1] == '--https':
            use_https = True
        elif sys.argv[1] == '--generate-cert':
            if generate_ssl_cert():
                print("\n✅ 证书生成完成！")
                print("💡 现在可以使用: python web_gui.py --https")
            sys.exit(0)
        elif sys.argv[1] == '--help':
            print("🌐 数字水印Web界面")
            print("用法:")
            print("  python web_gui.py              # HTTP服务器（默认）")
            print("  python web_gui.py --https      # HTTPS服务器")
            print("  python web_gui.py --generate-cert # 生成SSL证书")
            print("  python web_gui.py --help       # 显示帮助")
            sys.exit(0)
    
    start_server(use_https) 