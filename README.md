# AI Progress Digest（自托管多租户）

面向运营方的一站式“AI 进展早报/晚报”服务。支持多租户（多个付费客户），自动拉取学术与社区趋势内容，按订阅者配置过滤、评分、摘要，并投递到多种渠道。

## 功能概览
- 多租户：订阅者与渠道配置独立
- 定时：每天两次（Asia/Shanghai 08:00/20:00）
- 渠道：飞书群机器人、企业微信机器人、企业微信应用消息、SMTP 邮件、微信公众号草稿发布
- 可选：X/Twitter 趋势（仅官方 API）
- 可选：LLM 摘要（OpenAI 兼容接口，带缓存）

## 目录结构
- `src/` 主逻辑
- `config/` 关键词、屏蔽词、默认分类
- `digests/` 输出内容
- `data/` SQLite 数据库（运行时生成）

## 部署（Docker Compose）
1. 准备环境变量（推荐使用 `.env`）：
   - `SAFE_MODE=true`
   - `ENABLE_LLM=false`
   - `LLM_BASE_URL=https://api.example.com`
   - `LLM_API_KEY=...`
   - `LLM_MODEL=gpt-4o-mini`
   - `X_BEARER_TOKEN=...`（可选）

2. 启动：
```bash
docker-compose -f docker/docker-compose.yml up -d
```

3. 查看日志：
```bash
docker logs -f ai-digest
```

## 订阅者与渠道配置（CLI）
初始化数据库：
```bash
python -m src.admin init-db
```

新增订阅者：
```bash
python -m src.admin add-subscriber --name "客户A" --timezone Asia/Shanghai
```

新增投递渠道（飞书群机器人）：
```bash
python -m src.admin add-delivery   --subscriber-id 1   --channel-type feishu_webhook   --config-json '{"webhook_url":"https://open.feishu.cn/open-apis/bot/v2/hook/xxx","msg_format":"text"}'
```

运行一次（手动触发）：
```bash
python -m src.main --mode once --period AM --subscriber-id 1
```

## 渠道配置说明
### 飞书群机器人（Feishu）
- `channel_type`: `feishu_webhook`
- `config`:
  - `webhook_url`
  - `msg_format`: `text|post|card`（默认 text）

### 企业微信机器人（WeCom Webhook）
- `channel_type`: `wecom_webhook`
- `config`:
  - `webhook_url`
  - `msgtype`: `markdown|text`（默认 markdown）

### 企业微信应用消息（WeCom App）
- `channel_type`: `wecom_app`
- `config`:
  - `corpid`
  - `corpsecret`
  - `agentid`
  - `touser`/`toparty`/`totag`（至少一个）
  - `msgtype`: `markdown|text`

### SMTP 邮件
- `channel_type`: `email_smtp`
- `config`:
  - `smtp_host` / `smtp_port`
  - `smtp_user` / `smtp_pass`
  - `from`
  - `to`（数组）
  - `use_tls`

### 微信公众号（发布文章）
- `channel_type`: `wechat_oa_publish`
- `config`:
  - `appid` / `appsecret`
  - `author`
  - `title_prefix`
  - `thumb_media_id`（可选，缺省时可上传 `cover_image_path`）
  - `cover_image_path`（缺省为 `assets/wechat_cover.jpg`）
  - `need_open_comment` / `only_fans_can_comment`

> MVP 仅实现“发布文章”流程（草稿 -> 发布），不做群发。

## 运行模式
- `selfhost`：本地常驻调度（08:00/20:00, Asia/Shanghai）
- `once`：单次运行
- `actions`：用于 GitHub Actions（单次运行）

## GitHub Actions 单订阅者模式（无 DB）
Actions 模式默认不读取 SQLite，只从环境变量/Secrets 构建一个订阅者与其投递渠道，适合自用。
该模式不持久化历史/去重/摘要缓存/投递日志。

基础订阅者环境变量（可选）：
- `ACTIONS_SUBSCRIBER_NAME`：订阅者名称
- `ACTIONS_TIMEZONE`：时区（默认 `Asia/Shanghai`）
- `ACTIONS_ARXIV_CATEGORIES`：逗号分隔，如 `cs.AI,cs.LG`
- `ACTIONS_POSITIVE_KEYWORDS`：逗号分隔
- `ACTIONS_MAX_ITEMS`：整数
- `ACTIONS_HIDE_SOURCES`：`true/false`
- `ACTIONS_ENABLE_X_TRENDS`：`true/false`
- `ACTIONS_X_WOEID`：整数
- `ACTIONS_INCLUDE_ARTICLE_URL`：`true/false`

渠道 Secrets（按需设置）：
- 飞书：`FEISHU_WEBHOOK_URL` `FEISHU_MSG_FORMAT`
- 企微机器人：`WECOM_WEBHOOK_URL` `WECOM_WEBHOOK_MSGTYPE`
- 企微应用：`WECOM_CORPID` `WECOM_CORPSECRET` `WECOM_AGENTID` `WECOM_TOUSER`/`WECOM_TOPARTY`/`WECOM_TOTAG` `WECOM_MSGTYPE`
- SMTP：`SMTP_HOST` `SMTP_PORT` `SMTP_USER` `SMTP_PASS` `SMTP_FROM` `SMTP_TO` `SMTP_USE_TLS`
- 微信公众号：`WECHAT_OA_APPID` `WECHAT_OA_APPSECRET` `WECHAT_OA_AUTHOR` `WECHAT_OA_TITLE_PREFIX` `WECHAT_OA_THUMB_MEDIA_ID` `WECHAT_OA_COVER_IMAGE_PATH`

## 环境变量
- `SAFE_MODE`：默认 true，仅允许 arXiv + HuggingFace
- `ENABLE_LLM`：是否开启 LLM 摘要
- `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL`
- `X_BEARER_TOKEN`：X/Twitter 官方 API token（可选）
- `X_TRENDS_WOEID`：趋势区域（默认 1=全球）
- `LOG_LEVEL`：日志等级（默认 INFO）
- `HTTP_TIMEOUT`：网络超时（默认 20 秒）

## 合规/过滤说明
- Safe Mode 默认开启，避免新闻/政治域名
- 全局屏蔽词/域名位于 `config/blocked_keywords.txt` / `config/blocked_domains.txt`
- 每个订阅者可在 `settings_json` 中配置白名单/黑名单
- `hide_sources` 可隐藏对外消息中的链接（内部仍保存）

## 企业微信机器人限制说明
企业微信“群机器人”在部分外部联系群场景可能受限，需要提前确认群类型与权限。

## X API 说明
仅使用官方 API（需付费/限额），不开启时不会调用与抓取。
