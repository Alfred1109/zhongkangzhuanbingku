# 数字水印系统

一个支持图片、视频、PDF的鲁棒数字水印系统，具有强大的抗攻击能力和加密保护功能。

## ✨ 主要特性

- 🖼️ **多格式支持**：图片（JPG/PNG/BMP/TIFF）、视频（MP4/AVI/MOV）、PDF
- 🔐 **加密保护**：AES-256加密算法保护水印数据
- 🛡️ **鲁棒性强**：抗压缩、缩放、旋转等常见攻击
- 🔬 **先进算法**：基于DCT和DWT的频域水印技术
- 🎯 **盲检测**：无需原始文件即可提取水印
- ⚡ **高性能**：优化的算法实现，处理速度快

## 🏗️ 系统架构

```
数字水印系统
├── 核心引擎 (WatermarkEngine)
├── 媒体处理器
│   ├── 图像处理器 (ImageProcessor)
│   ├── 视频处理器 (VideoProcessor)
│   └── PDF处理器 (PDFProcessor)
├── 水印算法
│   ├── DCT水印 (DCTWatermark)
│   └── DWT水印 (DWTWatermark)
└── 加密模块 (WatermarkEncryption)
```

## 🚀 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 基本使用

```bash
# 嵌入水印
python main.py embed input.jpg output.jpg --watermark "版权信息" --password "123456"

# 提取水印
python main.py extract output.jpg --password "123456"

# 查看支持格式
python main.py formats
```

### Python API 使用

```python
from watermark import WatermarkEngine

# 创建引擎
engine = WatermarkEngine()

# 嵌入水印
success = engine.embed_watermark(
    input_path="image.jpg",
    output_path="watermarked.jpg", 
    watermark_data="我的水印",
    password="secret123"
)

# 提取水印
watermark = engine.extract_watermark(
    input_path="watermarked.jpg",
    password="secret123"
)
print(f"提取的水印: {watermark}")
```

## 🔧 配置选项

可通过 `config.yaml` 文件或代码配置系统参数：

```python
config = {
    'watermark': {
        'algorithm': 'DCT',      # 算法选择
        'strength': 0.1,         # 水印强度
        'block_size': 8          # DCT块大小
    },
    'encryption': {
        'algorithm': 'AES-256',  # 加密算法
        'key_size': 32           # 密钥长度
    },
    'quality': {
        'compression_level': 95  # 输出质量
    }
}

engine = WatermarkEngine(config)
```

## 📊 算法对比

| 算法 | 优势 | 适用场景 |
|------|------|----------|
| DCT  | 抗JPEG压缩强，计算效率高 | 图像水印，兼容性要求高 |
| DWT  | 多分辨率特性，抗几何攻击 | 高质量要求，复杂攻击环境 |

## 🛡️ 安全特性

- **AES-256加密**：军用级别的数据保护
- **PBKDF2密钥派生**：防止密码暴力破解
- **盐值随机化**：每次加密使用不同盐值
- **完整性验证**：自动检测水印完整性

## 🎯 应用场景

- **版权保护**：为数字内容添加版权标识
- **来源追踪**：追踪文件传播路径
- **防伪认证**：验证文件真实性
- **隐私标记**：嵌入隐私或机密标识

## 📈 性能指标

- **处理速度**：1080p图像 < 2秒
- **图像质量**：PSNR > 40dB
- **水印容量**：可变长度，最大取决于载体大小
- **鲁棒性**：抗JPEG压缩、缩放、旋转

## 🔬 技术原理

### DCT水印算法
1. 将图像分割为8×8像素块
2. 对每个块进行DCT变换
3. 在中频系数中嵌入水印比特
4. 逆DCT变换重构图像

### 加密流程
1. 使用PBKDF2从密码派生密钥
2. AES-256-CBC模式加密水印数据
3. 添加盐值和初始化向量
4. 将加密数据嵌入载体

## 📚 API 文档

### WatermarkEngine

#### `embed_watermark(input_path, output_path, watermark_data, password=None)`
嵌入水印到文件中。

**参数：**
- `input_path`: 输入文件路径
- `output_path`: 输出文件路径  
- `watermark_data`: 水印数据（字符串或字节）
- `password`: 可选的加密密码

**返回：** `bool` - 操作是否成功

#### `extract_watermark(input_path, password=None)`
从文件中提取水印。

**参数：**
- `input_path`: 输入文件路径
- `password`: 可选的解密密码

**返回：** 提取的水印数据或None

## 🧪 测试用例

```bash
# 运行测试
python -m pytest tests/ -v

# 生成覆盖率报告
python -m pytest tests/ --cov=watermark --cov-report=html
```

## 📦 项目结构

```
watermark/
├── watermark/                 # 主要模块
│   ├── core/                 # 核心引擎
│   ├── processors/           # 媒体处理器
│   ├── algorithms/           # 水印算法
│   └── crypto/              # 加密模块
├── tests/                    # 测试用例
├── examples/                 # 示例代码
├── docs/                     # 文档
├── main.py                   # 命令行工具
├── config.yaml               # 配置文件
└── requirements.txt          # 依赖列表
```

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🆘 支持

如果您遇到问题或有建议，请：

1. 查看 [文档](docs/)
2. 搜索 [Issues](../../issues)
3. 创建新的 [Issue](../../issues/new)

## 🔗 相关链接

- [算法原理详解](docs/algorithms.md)
- [性能测试报告](docs/performance.md)
- [安全分析报告](docs/security.md) 