# 数据转换层使用指南

## 概述

数据转换层是医学临床科研专病数据管理平台的核心组件之一，负责处理数据格式转换、缓存管理和临时文件管理等功能。该层为上层应用提供统一的数据处理接口，大大提高了系统性能和数据处理效率。

本指南详细介绍数据转换层的各个模块及其使用方法。

## 模块结构

数据转换层包含以下主要模块：

1. **DataConversion**：数据格式转换
2. **ResultCache**：分析结果缓存
3. **DatasetCache**：数据集缓存
4. **TempFileManager**：临时文件管理
5. **DataLayer**：统一数据处理接口

## 1. 数据格式转换 (DataConversion)

`DataConversion` 类提供各种数据格式与 pandas DataFrame 之间的转换功能。

### 主要功能

- 将多种格式的数据转换为 DataFrame
- 将 DataFrame 转换为多种格式
- 自动检测数据格式

### 使用示例

```python
from analysispy.utils.data_conversion import DataConversion

# 将字典转换为DataFrame
data = {
    'id': [1, 2, 3],
    'name': ['Alice', 'Bob', 'Charlie'],
    'age': [25, 30, 35]
}
df = DataConversion.convert_to_dataframe(data)

# 将DataFrame转换为JSON
json_data = DataConversion.dataframe_to_format(df, 'json')

# 将DataFrame保存为CSV文件
DataConversion.dataframe_to_format(df, 'csv', 'output.csv')

# 从CSV文件加载DataFrame
df2 = DataConversion.convert_to_dataframe('output.csv')
```

### 支持的格式

- **输入格式**：dict, list, json, csv, excel, sql, DataFrame
- **输出格式**：dict, list, json, csv, excel, sql

## 2. 结果缓存管理 (ResultCache)

`ResultCache` 类负责缓存和管理分析结果，避免重复计算，提高系统性能。

### 主要功能

- 缓存分析结果
- 根据缓存ID检索结果
- 管理缓存有效期
- 清理过期缓存

### 使用示例

```python
from analysispy.utils.data_conversion import ResultCache
import pandas as pd

# 准备分析结果
df = pd.DataFrame({'value': [1, 2, 3, 4, 5]})
result = {
    'mean': df['value'].mean(),
    'sum': df['value'].sum(),
    'std': df['value'].std()
}

# 缓存结果
parameters = {'dataset_id': '123', 'variables': ['value']}
cache_id = ResultCache.cache_result(
    result_data=result,
    analysis_type='descriptive',
    parameters=parameters,
    meta_info={'description': '简单统计分析'}
)

# 获取缓存的结果
cached_result, meta_data = ResultCache.get_result(cache_id)

# 删除缓存
ResultCache.delete_result(cache_id)

# 清理过期缓存
ResultCache.cleanup_expired_cache(days=7)  # 清理7天前的缓存
```

## 3. 数据集缓存 (DatasetCache)

`DatasetCache` 类负责缓存和管理数据集，提高数据访问效率。

### 主要功能

- 缓存数据集
- 获取缓存的数据集
- 数据集预览
- 列出所有缓存的数据集
- 清理过期数据集

### 使用示例

```python
from analysispy.utils.dataset_cache import DatasetCache
import pandas as pd

# 准备数据集
df = pd.DataFrame({
    'id': [1, 2, 3],
    'value': [10, 20, 30]
})

# 缓存数据集
meta_info = {'source': 'database', 'description': '测试数据集'}
dataset_id = DatasetCache.cache_dataset(df, meta_info=meta_info)

# 获取缓存的数据集
cached_df, meta = DatasetCache.get_dataset(dataset_id)

# 获取数据集预览
preview_df = DatasetCache.get_dataset_preview(dataset_id)

# 列出所有缓存的数据集
datasets = DatasetCache.list_cached_datasets()

# 删除缓存的数据集
DatasetCache.delete_dataset(dataset_id)

# 清理过期数据集
DatasetCache.cleanup_expired_datasets(days=7)  # 清理7天前的数据集
```

## 4. 临时文件管理 (TempFileManager)

`TempFileManager` 类负责创建和管理临时文件，支持自动清理过期文件。

### 主要功能

- 创建临时文件
- 创建临时目录
- 删除临时文件
- 清理过期临时文件

### 使用示例

```python
from analysispy.utils.temp_file_manager import TempFileManager

# 创建临时文本文件
text_file = TempFileManager.create_temp_file(
    prefix='report_',
    suffix='.txt',
    content="这是一个临时文件内容"
)

# 创建临时二进制文件
binary_file = TempFileManager.create_temp_file(
    prefix='image_',
    suffix='.bin',
    content=b'\x00\x01\x02\x03',
    binary=True
)

# 创建临时目录
temp_dir = TempFileManager.create_temp_dir(prefix='analysis_')

# 删除临时文件
TempFileManager.delete_temp_file(text_file)

# 清理过期临时文件
TempFileManager.cleanup_old_files(hours=24)  # 清理24小时前的文件
```

## 5. 数据层集成 (DataLayer)

`DataLayer` 类整合了上述所有功能，提供统一的数据处理接口。

### 主要功能

- 获取数据集（支持缓存）
- 获取数据集预览
- 创建临时数据库
- 保存分析结果
- 清理过期缓存和临时文件

### 使用示例

```python
from analysispy.utils.data_layer import DataLayer
import pandas as pd

# 获取数据集
df = DataLayer.get_dataset('dataset_123', use_cache=True)

# 获取数据集预览
preview = DataLayer.get_dataset_preview('dataset_123')

# 创建临时数据库
db_path, table_name = DataLayer.create_temp_db(df)

# 保存分析结果
result = {'mean': 10.5, 'median': 9.0, 'std': 2.3}
result_info = DataLayer.save_analysis_result(
    result_data=result,
    analysis_type='descriptive',
    parameters={'dataset_id': 'dataset_123'},
    output_format='json'
)

# 清理过期缓存和临时文件
cleanup_info = DataLayer.cleanup()
```

## 最佳实践

1. **优先使用 DataLayer**：大多数情况下，应该优先使用 `DataLayer` 类提供的统一接口，而不是直接使用底层模块。

2. **合理设置缓存有效期**：根据数据更新频率和系统资源情况，合理设置缓存有效期。

3. **定期清理缓存**：在系统负载较低时定期清理过期缓存，避免占用过多磁盘空间。

4. **异常处理**：所有数据转换层的函数都有完善的异常处理，但调用者仍应捕获可能的异常并妥善处理。

5. **大数据集处理**：处理大型数据集时，考虑使用数据分区或流式处理，避免内存溢出。

## 示例脚本

项目提供了一个完整的示例脚本 `examples/data_layer_example.py`，演示了数据转换层的各种功能。可以运行该脚本了解各模块的使用方法：

```bash
python examples/data_layer_example.py
```

## 注意事项

1. 缓存目录默认位于 `analysispy/cache/` 下，包含 `results`、`datasets` 和 `temp` 三个子目录。

2. 所有缓存和临时文件都有默认的有效期（通常为7天），过期后会被自动清理。

3. 数据转换层的所有操作都会记录日志，可以通过配置日志级别控制日志输出详细程度。

4. 在多进程环境下使用时，需要注意文件锁和并发访问问题。

## 性能优化建议

1. 对于频繁访问的数据集，可以预先缓存并设置较长的有效期。

2. 对于计算密集型的分析任务，应该优先检查结果缓存，避免重复计算。

3. 定期清理过期缓存和临时文件，避免占用过多磁盘空间。

4. 对于超大数据集，考虑使用数据分区或流式处理，避免一次性加载全部数据。 