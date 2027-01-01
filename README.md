# MetaDocs-F

[mihomo（虚空终端）](https://github.com/MetaCubeX/mihomo)中文文档站，信息架构与页面版式参照 [sing-box 文档](https://sing-box.sagernet.org/zh-Hans/docs/)实现。

- 内容来源：[MetaCubeX/Meta-Docs](https://github.com/MetaCubeX/Meta-Docs) 中文文档（`content/` 目录，未作内容改写）
- 版式：参照 sing-box 文档站（顶部品牌栏 + 分区导航 + 当前分区侧边栏 + 本页目录 + 正文排版），使用 Python 静态生成器 `build.py` 自行实现，无第三方主题
- 功能：明暗主题切换（记忆偏好）、Ctrl/⌘+K 全站搜索、标签页、Mermaid 图表、代码复制、下载列表（实时读取 mihomo GitHub Releases）

## 本地构建与预览

```bash
pip install markdown pygments
python build.py          # 生成到 _site/（默认按 /<仓库名>/ 前缀）
BASE_URL=/ python build.py   # 本地根路径预览
```

预览：`cd _site && python -m http.server 8000`

## 部署

推送至 `main` 分支后，GitHub Actions（`.github/workflows/deploy.yml`）自动构建并发布到 GitHub Pages。
