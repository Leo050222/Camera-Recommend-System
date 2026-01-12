# Camera Recommendation System

相机推荐系统 - 基于向量检索的智能相机推荐平台

## 项目简介

这是一个智能相机推荐系统，通过爬取相机规格数据，使用向量嵌入技术实现基于用户需求的相机推荐。

## 功能特性

- 📷 相机数据爬取与处理
- 🔍 向量检索与相似度匹配
- 💬 智能推荐系统
- 🎨 现代化前端界面

## 技术栈

- **后端**: Python
- **前端**: React + Vite + Tailwind CSS
- **向量检索**: 嵌入向量技术

## 项目结构

```
.
├── crawler/          # 数据爬取模块
├── embed/            # 向量嵌入生成
├── frontend/         # 前端应用
├── evaluation/       # 评估数据
└── *.py             # 主要功能脚本
```

## 安装与运行

### 后端

```bash
# 安装依赖
pip install -r requirements.txt

# 运行爬虫
python crawler/crawl_detailed_specs.py
```

### 前端

```bash
cd frontend
npm install
npm start
```

## 许可证

MIT License
