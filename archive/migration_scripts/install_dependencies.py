#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
依赖包安装脚本
自动检测环境并安装项目所需的所有依赖包
"""

import subprocess
import sys
import os
import platform
from pathlib import Path

def print_header(title):
    """打印标题"""
    print("\n" + "="*60)
    print(f" {title}")
    print("="*60)

def print_step(step, description):
    """打印步骤"""
    print(f"\n📋 步骤 {step}: {description}")
    print("-" * 40)

def run_command(command, description="", check=True):
    """运行命令并处理错误"""
    print(f"🔧 {description}")
    print(f"执行命令: {command}")
    
    try:
        result = subprocess.run(command, shell=True, check=check, 
                              capture_output=True, text=True)
        if result.stdout:
            print(f"✅ 输出: {result.stdout.strip()}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ 错误: {e}")
        if e.stderr:
            print(f"错误详情: {e.stderr.strip()}")
        return False

def check_python_version():
    """检查Python版本"""
    print_step(1, "检查Python版本")
    
    version = sys.version_info
    print(f"当前Python版本: {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ 错误: 需要Python 3.8或更高版本")
        return False
    
    print("✅ Python版本符合要求")
    return True

def check_pip():
    """检查pip是否可用"""
    print_step(2, "检查pip包管理器")
    
    try:
        import pip
        print(f"✅ pip版本: {pip.__version__}")
        return True
    except ImportError:
        print("❌ pip未安装，尝试安装pip...")
        return run_command("python -m ensurepip --upgrade", "安装pip")

def upgrade_pip():
    """升级pip到最新版本"""
    print_step(3, "升级pip到最新版本")
    return run_command("python -m pip install --upgrade pip", "升级pip")

def install_core_dependencies():
    """安装核心依赖"""
    print_step(4, "安装核心依赖包")
    
    core_packages = [
        "Flask==2.3.3",
        "Flask-SQLAlchemy==3.1.1", 
        "Flask-Login==0.6.2",
        "pandas==2.1.2",
        "numpy==1.26.1",
        "Pillow==10.1.0"
    ]
    
    print("安装核心包（Flask, pandas, numpy等）...")
    for package in core_packages:
        if not run_command(f"pip install {package}", f"安装 {package}", check=False):
            print(f"⚠️ 警告: {package} 安装失败，继续安装其他包...")
    
    return True

def install_optional_dependencies():
    """安装可选依赖"""
    print_step(5, "安装可选依赖包")
    
    optional_packages = [
        ("opencv-python==4.8.1.78", "图像处理功能"),
        ("scipy==1.11.4", "科学计算功能"),
        ("statsmodels==0.14.0", "统计分析功能"),
        ("lifelines==0.27.8", "生存分析功能"),
        ("seaborn==0.13.0", "数据可视化增强"),
        ("streamlit==1.31.0", "analysispy模块支持")
    ]
    
    for package, description in optional_packages:
        print(f"\n安装 {package} ({description})...")
        if not run_command(f"pip install {package}", f"安装 {package}", check=False):
            print(f"⚠️ 警告: {package} 安装失败，{description}可能不可用")

def install_from_requirements():
    """从requirements.txt安装所有依赖"""
    print_step(6, "从requirements.txt安装完整依赖")
    
    requirements_file = Path("requirements.txt")
    if not requirements_file.exists():
        print("❌ 错误: requirements.txt文件不存在")
        return False
    
    print("安装requirements.txt中的所有依赖...")
    return run_command("pip install -r requirements.txt", "安装完整依赖列表", check=False)

def verify_installation():
    """验证关键包是否安装成功"""
    print_step(7, "验证安装结果")
    
    critical_packages = [
        "flask",
        "pandas", 
        "numpy",
        "PIL",
        "matplotlib",
        "plotly"
    ]
    
    failed_packages = []
    
    for package in critical_packages:
        try:
            __import__(package)
            print(f"✅ {package} 安装成功")
        except ImportError:
            print(f"❌ {package} 安装失败")
            failed_packages.append(package)
    
    if failed_packages:
        print(f"\n⚠️ 以下关键包安装失败: {', '.join(failed_packages)}")
        print("建议手动安装这些包或检查错误信息")
        return False
    
    print("\n🎉 所有关键包安装成功！")
    return True

def show_system_info():
    """显示系统信息"""
    print_header("系统环境信息")
    
    print(f"操作系统: {platform.system()} {platform.release()}")
    print(f"架构: {platform.machine()}")
    print(f"Python版本: {sys.version}")
    print(f"Python路径: {sys.executable}")
    
    # 检查虚拟环境
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("✅ 运行在虚拟环境中")
    else:
        print("⚠️ 未使用虚拟环境（建议使用虚拟环境）")

def show_next_steps():
    """显示后续步骤"""
    print_header("安装完成 - 后续步骤")
    
    print("🎯 接下来您可以:")
    print("1. 运行应用: python app.py")
    print("2. 检查功能: 访问 http://localhost:6003")
    print("3. 查看文档: 阅读 README.md")
    print("4. 测试API: 运行 python test_admin_api_upload.py")
    
    print("\n📚 相关文档:")
    print("- 依赖分析报告: 依赖包完整分析报告.md")
    print("- API文档: APK上传接口文档.md")
    print("- 权限说明: API权限问题修复说明.md")
    
    print("\n🆘 如果遇到问题:")
    print("1. 检查Python版本是否 >= 3.8")
    print("2. 确保网络连接正常")
    print("3. 尝试使用虚拟环境")
    print("4. 查看错误日志并搜索解决方案")

def main():
    """主函数"""
    print_header("项目依赖包自动安装脚本")
    print("此脚本将自动安装项目运行所需的所有Python包")
    
    # 显示系统信息
    show_system_info()
    
    # 检查基础环境
    if not check_python_version():
        sys.exit(1)
    
    if not check_pip():
        sys.exit(1)
    
    # 升级pip
    upgrade_pip()
    
    # 安装依赖
    install_core_dependencies()
    install_optional_dependencies()
    install_from_requirements()
    
    # 验证安装
    if verify_installation():
        show_next_steps()
        print("\n🎉 依赖安装完成！项目已准备就绪。")
    else:
        print("\n⚠️ 安装过程中遇到一些问题，请检查上述错误信息。")
        print("您仍然可以尝试运行应用，某些功能可能不可用。")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ 用户中断安装过程")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ 安装过程中发生未预期的错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
