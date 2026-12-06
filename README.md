# Day News

2026-12-06（UTC）的离线全球新闻简报。页面不依赖登录、CDN 或实时 API，可部署到任意静态站点或 GitHub Pages 子路径，也可完整解压后双击 `index.html`。

## 运行

- 直接打开 `index.html`；或在仓库根目录运行 `python -m http.server 8000`，访问 `http://127.0.0.1:8000/`。
- 新闻、翻译或地图 JSON 修改后，运行 `python tools/build_bundle.py`，更新供 `file://` 使用的数据包。
- Make.fun 评审图：使用 Python 3.13 运行 `python main.py`。Linux/评审环境输出到 `/output/entry.png`；Windows 本地验证输出到 `output/entry.png`。程序只使用标准库。
- 项目验证：`python tests/validate_project.py`。

## 数据结构

- `data/dates.json`：可编辑日期索引。
- `data/news/2026-12-06.json`：新闻、来源、UTC 日期、证据标签和坐标。
- `data/translations/2026-12-06.json`：简中、日、英、西、法、葡六种语言。
- `data/map/ne_110m_admin_0_countries.geojson`：Natural Earth 1:110m 国家边界离线数据。
- `assets/data-bundle.js`：由上述 JSON 机械生成的离线副本，不作为编辑源。

`confirmed` 表示报道中的事件或公开声明已由列明来源确认；`attributed` 表示内容是当事方、机构或匿名消息人士的说法；`preliminary` 表示初步计票；`scheduled` 表示未来安排。编辑热度为 1–5 的展示性判断，不代表事实置信度。

## 地理数据与版权

地图使用 [Natural Earth 1:110m Admin 0 Countries](https://www.naturalearthdata.com/downloads/110m-cultural-vectors/110m-admin-0-countries/)，Natural Earth 数据为 public domain。网页在 Canvas 上按经纬度实时投影国家边界，不复制、嵌入或改画任何新闻机构制作的参考新闻图。新闻标题与摘要为本项目编辑性概述；原文版权归各来源所有。

## 交互与无障碍

拖动地球仪或在其获得焦点后使用方向键旋转。点击地区名或可见标记定位；中东和亚洲卡片可用左右按钮横向翻页。移动端先展示地球仪，再展示卡片。焦点样式、减少动态效果偏好和键盘操作均受支持。

## 会话记录

Codex 客户端将原始会话保存在 `CODEX_HOME` 下的 `sessions` 目录。Make.fun 表单的转录本字段可选用客户端生成的原始会话文件。仓库中的数据 JSON 和 `test-results.json` 供项目维护与验证使用。
