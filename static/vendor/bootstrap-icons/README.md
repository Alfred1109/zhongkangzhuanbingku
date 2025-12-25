# Bootstrap Icons 本地图标库

本目录包含系统运行所需的Bootstrap Icons图标，已经下载到本地以减少对外部资源的依赖。

## 目录结构

- `font/`: 包含Bootstrap Icons的字体文件（woff和woff2格式）
- `icons/`: 包含单独的SVG图标文件

## 使用方法

### 方法1：使用字体图标（推荐）

在HTML中使用字体图标的方式：

```html
<i class="bi bi-database"></i>
```

这种方法需要在页面中引入Bootstrap Icons的CSS文件：

```html
<link rel="stylesheet" href="/static/css/bootstrap-icons.css">
```

### 方法2：使用单独的SVG图标

如果需要单独使用某个SVG图标，可以直接引用：

```html
<img src="/static/vendor/bootstrap-icons/icons/database.svg" alt="数据库图标">
```

或者在CSS中作为背景图片使用：

```css
.icon-database {
    background-image: url('/static/vendor/bootstrap-icons/icons/database.svg');
}
```

## 添加新图标

如果需要添加新的图标，请按照以下步骤操作：

1. 从Bootstrap Icons官网下载SVG图标：https://icons.getbootstrap.com/
2. 将SVG文件放入`icons/`目录
3. 如果使用字体图标，确保相应的字符已包含在字体文件中

## 图标列表

当前已包含的图标有：

- 基本操作图标：plus-circle, trash, x 等
- 数据相关图标：database, collection-fill 等
- 文件相关图标：files, file-earmark-excel 等
- 提示类图标：info-circle, exclamation-triangle 等
- 其他功能图标：search, download 等

更多图标可以在需要时添加。 