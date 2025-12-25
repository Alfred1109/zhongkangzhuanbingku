# API Key 和文件上传功能使用说明

## 功能概述

本系统新增了API Key管理功能和文件上传API接口，允许外部系统通过API key认证的方式上传文件到系统的uploads目录中。

## 功能特性

### 1. API Key 管理
- 管理员可以在系统设置页面生成和管理API key
- 支持重新生成API key（旧key立即失效）
- API key创建时间记录
- 安全的64位十六进制API key

### 2. 文件上传API
- 支持API key认证的文件上传
- 文件保存到uploads目录
- 自动生成唯一文件名避免冲突
- 支持多种认证头格式
- 完整的上传日志记录

## 使用方法

### 1. 生成API Key

1. 以管理员身份登录系统
2. 访问"系统设置"页面
3. 在"API Key 管理"部分点击"生成 API Key"按钮
4. 复制生成的API key并妥善保管

### 2. 使用文件上传API

#### API 端点
```
POST /api/upload
```

#### 认证方式
支持两种认证头格式：

**方式1：X-API-Key 头**
```
X-API-Key: your_api_key_here
```

**方式2：Authorization 头**
```
Authorization: Bearer your_api_key_here
```

#### 请求参数
- `file`: 要上传的文件（multipart/form-data格式）

#### 请求示例

**使用curl命令：**
```bash
# 使用X-API-Key头
curl -X POST \
  -H "X-API-Key: your_api_key_here" \
  -F "file=@/path/to/your/file.txt" \
  http://127.0.0.1:6000/api/upload

# 使用Authorization头
curl -X POST \
  -H "Authorization: Bearer your_api_key_here" \
  -F "file=@/path/to/your/file.txt" \
  http://127.0.0.1:6000/api/upload
```

**使用Python requests：**
```python
import requests

# 使用X-API-Key头
with open('test.txt', 'rb') as f:
    files = {'file': ('test.txt', f, 'text/plain')}
    headers = {'X-API-Key': 'your_api_key_here'}
    response = requests.post('http://127.0.0.1:6000/api/upload', 
                           files=files, headers=headers)

# 使用Authorization头
with open('test.txt', 'rb') as f:
    files = {'file': ('test.txt', f, 'text/plain')}
    headers = {'Authorization': 'Bearer your_api_key_here'}
    response = requests.post('http://127.0.0.1:6000/api/upload', 
                           files=files, headers=headers)
```

#### 响应格式

**成功响应 (200)：**
```json
{
  "success": true,
  "message": "文件上传成功",
  "data": {
    "filename": "test.txt",
    "unique_filename": "7a6c5f99fa3e442eb40f0a148e33ac60_test.txt",
    "size": 1024,
    "upload_time": "2025-07-26T02:39:20.322718",
    "uploaded_by": "admin"
  }
}
```

**错误响应：**
```json
{
  "success": false,
  "message": "错误描述"
}
```

#### 错误码说明
- `400`: 请求格式错误（如没有文件）
- `401`: 认证失败（API key无效或缺失）
- `403`: 用户账户被禁用
- `500`: 服务器内部错误

## 安全注意事项

1. **API Key 保护**
   - API key具有完整的文件上传权限，请妥善保管
   - 不要在代码中硬编码API key
   - 建议使用环境变量或配置文件存储API key

2. **访问控制**
   - 只有管理员可以生成和管理API key
   - API key与用户账户绑定，账户被禁用时API key也会失效

3. **文件安全**
   - 上传的文件会自动生成唯一文件名避免冲突
   - 系统会记录上传日志，包括上传用户和时间

## 文件存储

- 上传的文件保存在系统的 `uploads` 目录中
- 文件名格式：`{uuid}_{原始文件名}`
- 系统会自动创建uploads目录（如果不存在）

## 测试验证

系统提供了测试脚本 `test_api_simple.py` 用于验证功能：

```bash
python test_api_simple.py
```

测试脚本会验证：
- API key生成功能
- 无API key请求的拒绝
- 有效API key的文件上传
- 无效API key的拒绝
- 两种认证头格式的支持

## 故障排除

1. **API key生成失败**
   - 确保以管理员身份登录
   - 检查数据库连接是否正常

2. **文件上传失败**
   - 检查API key是否正确
   - 确认请求头格式是否正确
   - 检查文件是否存在且可读
   - 查看服务器日志获取详细错误信息

3. **权限问题**
   - 确保uploads目录有写入权限
   - 检查用户账户是否被禁用

## 功能验证

所有功能已通过完整测试验证：

✅ **API Key 生成功能**
- 管理员可以在系统设置页面生成API key
- 支持重新生成API key（旧key立即失效）
- API key安全存储在数据库中

✅ **文件上传API**
- 支持 `X-API-Key` 和 `Authorization: Bearer` 两种认证格式
- 正确拒绝无效或缺失的API key
- 文件自动保存到uploads目录
- 生成唯一文件名避免冲突
- 完整的上传日志记录

✅ **安全性验证**
- API key验证装饰器正常工作
- CSRF保护正确配置
- 用户权限检查有效

## 部署状态

- ✅ 应用程序运行在端口 6001
- ✅ 数据库迁移已完成
- ✅ API路由已注册
- ✅ Web界面已更新
- ✅ 功能测试通过

## 更新日志

- 2025-07-26: 初始版本发布
  - 添加API key管理功能
  - 实现文件上传API接口
  - 支持两种认证头格式
  - 完整的测试验证
  - 部署到生产环境（端口6001）
