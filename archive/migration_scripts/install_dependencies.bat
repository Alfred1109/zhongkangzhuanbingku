@echo off
chcp 65001 >nul
echo ================================================================
echo                    项目依赖包安装脚本
echo ================================================================
echo.

echo 📋 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: Python未安装或不在PATH中
    echo 请先安装Python 3.8或更高版本
    pause
    exit /b 1
)

echo ✅ Python环境检查通过
echo.

echo 📋 升级pip到最新版本...
python -m pip install --upgrade pip
if errorlevel 1 (
    echo ⚠️ 警告: pip升级失败，继续安装...
)
echo.

echo 📋 安装核心依赖包...
echo 正在安装Flask Web框架...
pip install Flask==2.3.3 Flask-SQLAlchemy==3.1.1 Flask-Login==0.6.2 Flask-WTF==1.2.1
if errorlevel 1 (
    echo ❌ Flask安装失败
    goto :error
)

echo 正在安装数据处理库...
pip install pandas==2.1.2 numpy==1.26.1
if errorlevel 1 (
    echo ❌ 数据处理库安装失败
    goto :error
)

echo 正在安装图像处理库...
pip install Pillow==10.1.0
if errorlevel 1 (
    echo ❌ 图像处理库安装失败
    goto :error
)

echo.
echo 📋 安装完整依赖列表...
if exist requirements.txt (
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ⚠️ 警告: 部分依赖安装失败，但核心功能应该可用
    )
) else (
    echo ⚠️ 警告: requirements.txt文件不存在
)

echo.
echo 📋 验证安装结果...
python -c "import flask, pandas, numpy; print('✅ 核心包验证成功')" 2>nul
if errorlevel 1 (
    echo ❌ 核心包验证失败
    goto :error
)

echo.
echo ================================================================
echo                        安装完成！
echo ================================================================
echo.
echo 🎉 依赖包安装成功！
echo.
echo 📋 接下来您可以:
echo   1. 运行应用: python app.py
echo   2. 访问系统: http://localhost:6003
echo   3. 查看文档: README.md
echo.
echo 📚 相关文档:
echo   - 依赖分析报告: 依赖包完整分析报告.md
echo   - API文档: APK上传接口文档.md
echo.
pause
exit /b 0

:error
echo.
echo ================================================================
echo                        安装失败！
echo ================================================================
echo.
echo ❌ 依赖包安装过程中遇到错误
echo.
echo 🔧 建议解决方案:
echo   1. 检查网络连接
echo   2. 确保Python版本 ^>= 3.8
echo   3. 尝试手动安装: pip install -r requirements.txt
echo   4. 使用虚拟环境: python -m venv venv
echo.
pause
exit /b 1
