# 📡 APK文件上传接口文档

## 🎯 接口概述

本文档描述了APK应用与服务器之间的文件上传接口规范，支持项目文件的上传和管理。

## 🔗 主要接口

### 1. **项目文件上传接口**

#### 基本信息
- **接口路径**: `/api/projects/upload`
- **请求方法**: `POST`
- **内容类型**: `multipart/form-data`
- **认证方式**: API Key认证

#### 请求参数

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `file` | File | ✅ | 要上传的文件 |
| `project_id` | String | ✅ | 项目ID |
| `file_type` | String | ❌ | 文件类型，默认为"data" |
| `description` | String | ❌ | 文件描述 |

#### 请求头
```http
Content-Type: multipart/form-data
X-API-Key: your_api_key_here
```

#### 请求示例
```http
POST /api/projects/upload HTTP/1.1
Host: localhost:6003
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary
X-API-Key: tiantan_hospital_api_key_2024

------WebKitFormBoundary
Content-Disposition: form-data; name="project_id"

2
------WebKitFormBoundary
Content-Disposition: form-data; name="file_type"

data
------WebKitFormBoundary
Content-Disposition: form-data; name="description"

APK上传的压缩文件
------WebKitFormBoundary
Content-Disposition: form-data; name="file"; filename="我的项目_2025-07-30_archive.zip"
Content-Type: application/zip

[文件二进制数据]
------WebKitFormBoundary--
```

#### 成功响应
```json
{
    "success": true,
    "message": "项目文件上传成功",
    "data": {
        "file_id": 123,
        "filename": "我的项目_2025-07-30_archive.zip",
        "unique_filename": "e361057e014a43a78bb4fd9860de8ade_我的项目_2025-07-30_archive.zip",
        "size": 1622879,
        "file_type": "data",
        "description": "APK上传的压缩文件",
        "project_id": 2,
        "project_name": "测试项目",
        "upload_time": "2025-07-30T01:55:59.688351",
        "uploaded_by": "admin"
    }
}
```

#### 错误响应

**缺少参数**
```json
{
    "success": false,
    "message": "缺少项目ID参数"
}
```

**项目不存在**
```json
{
    "success": false,
    "message": "项目ID 999 不存在"
}
```

**权限不足**
```json
{
    "success": false,
    "message": "您没有权限上传文件到此项目"
}
```

**文件上传失败**
```json
{
    "success": false,
    "message": "项目文件上传失败: 磁盘空间不足"
}
```

### 2. **项目文件列表接口**

#### 基本信息
- **接口路径**: `/projects/api/projects/{project_id}/files`
- **请求方法**: `GET`
- **认证方式**: 登录认证

#### 请求参数
| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `project_id` | Integer | ✅ | 项目ID（路径参数） |

#### 成功响应
```json
{
    "success": true,
    "files": [
        {
            "id": 123,
            "filename": "e361057e014a43a78bb4fd9860de8ade_我的项目_2025-07-30_archive.zip",
            "file_type": "raw_data",
            "original_type": "data",
            "description": "APK上传的压缩文件",
            "size": 1622879,
            "size_readable": "1.55 MB",
            "upload_date": "2025-07-30 01:55:59",
            "uploaded_by": 1,
            "uploaded_by_name": "admin"
        }
    ]
}
```

### 3. **文件下载接口**

#### 基本信息
- **接口路径**: `/projects/api/files/{file_id}/download`
- **请求方法**: `GET`
- **认证方式**: 登录认证

#### 请求参数
| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `file_id` | Integer | ✅ | 文件ID（路径参数） |

## 🔐 认证机制

### API Key认证
- **用途**: 用于APK等外部应用的文件上传
- **配置**: 在服务器配置中设置API Key
- **使用**: 在请求头中添加`X-API-Key`

### 登录认证
- **用途**: 用于Web界面的文件管理
- **机制**: 基于Session的用户认证
- **权限**: 项目创建者和协作者可访问

## 📁 文件类型映射

### 前端显示类型
| 原始类型 | 映射类型 | 显示名称 |
|---------|---------|---------|
| `data` | `raw_data` | 原始数据 |
| `report` | `completion` | 结题报告 |
| `attachment` | `other` | 其他文件 |

### 支持的文件类型
- `startup` - 启动文件
- `implementation` - 实施文件  
- `completion` - 结题文件
- `ethics` - 伦理文件
- `raw_data` - 原始数据
- `financial` - 财务文件
- `other` - 其他文件

## 🚀 APK集成示例

### Kotlin代码示例
```kotlin
// 文件上传服务调用
val uploadService = FileUploadService()
uploadService.uploadFile(
    serverUrl = "http://localhost:6003",
    file = compressedFile,
    destinationFolder = "uploads",
    apiKey = "tiantan_hospital_api_key_2024",
    callback = object : FileUploadService.UploadCallback {
        override fun onSuccess(response: UploadResponse) {
            Log.d("Upload", "上传成功: ${response.message}")
        }
        
        override fun onError(throwable: Throwable) {
            Log.e("Upload", "上传失败: ${throwable.message}")
        }
    }
)
```

### 服务器配置
```kotlin
// 服务器配置示例
ServerConfig(
    name = "天坛医院服务器",
    host = "localhost",
    port = 6003,
    serverType = ServerType.TIANTAN_HOSPITAL,
    authConfig = AuthConfig(
        apiKey = "tiantan_hospital_api_key_2024"
    )
)
```

## 📊 文件存储结构

### 服务器文件路径
```
projectfiles/
├── 1/                          # 项目1的文件
├── 2/                          # 项目2的文件
│   ├── e361057e014a43a78bb4fd9860de8ade_我的项目_2025-07-30_archive.zip
│   ├── 7f56e361e2d14262861b2797b25845c2_test_apk_connection.py
│   └── ae0ce7468bf24d088babb382f3aa7ef3_project_service_test.txt
└── 3/                          # 项目3的文件
```

### 数据库记录
```sql
-- project_files表结构
CREATE TABLE project_files (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    filename VARCHAR(255) NOT NULL,        -- 唯一文件名
    file_path VARCHAR(500) NOT NULL,       -- 文件存储路径
    file_type VARCHAR(50) NOT NULL,        -- 文件类型
    description TEXT,                      -- 文件描述
    size INTEGER,                          -- 文件大小（字节）
    uploaded_by INTEGER NOT NULL,          -- 上传用户ID
    upload_date DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

## ⚠️ 注意事项

### 文件大小限制
- 建议单个文件不超过100MB
- 服务器会自动处理文件大小检查

### 文件名处理
- 服务器会为每个文件生成唯一的文件名前缀
- 原始文件名会保留在数据库中
- 支持中文文件名

### 权限控制
- 只有项目创建者和协作者可以上传文件
- API Key需要与有效用户关联
- 文件访问遵循项目权限设置

### 错误处理
- 所有接口都返回统一的JSON格式
- 包含详细的错误信息和状态码
- 支持多语言错误消息
