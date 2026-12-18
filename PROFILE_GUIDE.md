# GitHub 主页全套优化操作清单 (`QingYan1012`)

以下配置可直接用于优化 [`https://github.com/QingYan1012`](https://github.com/QingYan1012) 的个人资料栏、置顶仓库与仓库整理。

---

## 1. 左侧个人资料栏（Settings -> Public profile）

- **Name**: `QingYan (青言)` 或 `QingYan1012`
- **Bio**:
  ```text
  Full-Stack & AI Agent Builder | Cross-Platform Apps (Tauri / Rust) · GIS & Live Media Pipelines
  ```
- **Website**: `https://qingyan1012.github.io/streamtv-sources/`（或个人博客/主页）
- **Location**: `China`（可选）
- **Email (public)**: 按需展示或保留 `dahuanhuandezhongzhongkong@gmail.com`

---

## 2. Overview 置顶仓库（Customize your pins · 精选 6 个原创项目）

取消默认回退的旧 Fork 展示，勾选以下 **6 个高质量原创仓库**：

1. `nexustv` — 跨平台 IPTV 与官方直播客户端（Tauri v2 + Rust + React 19）
2. `ovital-map-sources` — 奥维地图图源自动化采集、语义去重与测活分发管线
3. `streamtv-sources` — 每 6 小时自动 2-Hop 测活的直播源与 EPG 聚合门户
4. `media-downloader-web` — 本机多媒体下载与 AI 字幕处理套件（FastAPI + Vue 3）
5. `tiny-stack-vm-01` — 6.5 KB 精确语义栈虚拟机（4,000/4,000 Fuzz 零误差）
6. `tiny-chess-engine` — 4 KB 纯 Python 国际象棋引擎

---

## 3. 补全空白仓库简介（重点 4 个原创仓库）

目前有 17 个仓库缺少 Description，建议优先补齐首页/近期原创库：

- **`streamtv-sources`**:
  `Automated 24/7 IPTV live stream & XMLTV EPG aggregator: 2-hop async media verification, 27,000+ live channels & web portal.`
  Topics: `iptv`, `m3u`, `epg`, `xmltv`, `github-actions`, `python`

- **`streamtv`**:
  `Cross-platform IPTV live player prototype built with Flutter & Dart.`
  Topics: `flutter`, `dart`, `iptv`

- **`cf-server-monitor`**:
  `Lightweight edge server & node status monitor powered by Cloudflare Workers.`
  Topics: `cloudflare-workers`, `monitoring`, `javascript`

- **`Watermark-Studio-Professional`**:
  `Desktop batch watermark removal & image processing utility built with Python.`
  Topics: `python`, `image-processing`, `desktop-app`

---

## 4. 仓库列表降噪建议（提升访客第一印象）

建议在对应仓库 `Settings -> Danger Zone -> Change repository visibility` 将以下测试/练习/敏感标签仓库转为 **Private**（不删代码，仅不在公开列表刷屏）：

- MLH 训练营练习库：`mlh-communicate-markdown`、`mlh-review-pull-requests`、`mlh-intro-to-github`、`mlh-code-with-codespaces`
- 重复临时分叉：`LibreTV-bcbef`、`LibreTV-7e7be`
- 含敏感关键词的 Fork：`qwen21-nsfw-pose-skill`（若无公开协作需求建议转私有）
- 无简介且长期不维护的旧 Fork：`TV`（或者为常用 Fork 补上简短描述）
