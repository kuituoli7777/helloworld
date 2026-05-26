# AI Agent 视频带货工具

这是一个本地优先的 CLI 项目骨架，目标是把“产品资料检索、产品参数结构化、带货文章撰写、可编辑 PPT 生成、配音和视频合成”拆成可审核、可复用、可批量化的半自动工作流。

第一版重点不是复杂生成效果，而是稳定的工程契约：

- 每个阶段都有明确输入输出。
- 所有中间产物保存到 `outputs/`。
- 每个 Skill 可以独立测试和替换。
- 结构化产物使用 schema 校验。
- 关键节点为人工审核预留文件边界。

## MVP 流程

```text
configs/sample_product.yaml
  -> Product Research Skill
  -> Sales Copywriting Skill
  -> Deck Generation Skill
  -> Video Production Skill
  -> Quality Review Module
  -> outputs/<product>/run_<timestamp>/
```

当前 runner 会生成接近真实格式的 mock 产物：

- `research.json`
- `comparison.csv`
- `source_report.md`
- `article.md`
- `video_script.md`
- `compliance_notes.md`
- `deck_plan.json`
- `deck.pptx`
- `voiceover.txt`
- `narration.wav`
- `subtitles.srt`
- `video.mp4`
- `quality_report.md`
- `manifest.json`

## 安装

建议使用虚拟环境：

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## 运行最小示例

```bash
sales-agent run --config configs/sample_product.yaml
```

只运行产品研究阶段：

```bash
sales-agent research --config configs/sample_product.yaml
```

基于研究结果生成文案：

```bash
sales-agent write --product outputs/示例降噪耳机 --config configs/sample_product.yaml
```

基于文案生成可编辑 PPT：

```bash
sales-agent deck --product outputs/示例降噪耳机 --config configs/sample_product.yaml
```

基于 PPT 和 speaker notes 生成视频：

```bash
sales-agent video --product outputs/示例降噪耳机 --config configs/sample_product.yaml
```

## LLM Provider 配置

默认使用本地 `mock` provider，不依赖外部服务：

```yaml
llm:
  provider: "mock"
  model: "mock"
```

可以预留 HTTP 模型服务：

```yaml
llm:
  provider: "http"
  model: "your-model-name"
  endpoint: "https://your-llm-service.example.com/generate"
  api_key_env: "SALES_AGENT_LLM_API_KEY"
  timeout_seconds: 30
```

API key 只从环境变量读取：

```bash
set SALES_AGENT_LLM_API_KEY=your_key
```

如果没有配置真实 provider、缺少 API key，或 LLM 返回异常内容，系统会自动回退到 mock extractor / template writer，保证 MVP 流程不中断。

## Web 审核后台

启动本地审核后台：

```bash
sales-agent web --host 127.0.0.1 --port 8000
```

打开：

```text
http://127.0.0.1:8000
```

MVP 页面包括任务列表、产品研究结果、文案预览、PPT 下载、视频预览/下载、质量报告和 manifest 查看。接口 `GET /api/tasks` 会返回 `outputs/` 下的任务列表。

也可以只查看 CLI：

```bash
sales-agent --help
```

## 目录结构

```text
configs/
  sample_product.yaml

sales_agent/
  cli.py
  schemas/
  workflows/
  review/
  utils/
  skills/
    product_research/
    sales_copywriting/
    deck_generation/
    video_production/

outputs/
  .gitkeep

tests/
```

## 后续实现重点

1. Product Research：接入真实搜索、网页抓取、来源可靠性评级和冲突检测。
2. Sales Copywriting：接入 LLM provider，并加入更严格的合规表达扫描。
3. Deck Generation：完善模板系统、备注写入和文字溢出处理。
4. Video Production：接入真实 TTS、PPT 导图、FFmpeg 合成和字幕对齐。
5. Quality Review：增加规则引擎、schema 深度检查和人工审核状态。
