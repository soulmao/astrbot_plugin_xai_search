# XAI 搜索工具插件

AstrBot 插件，集成 XAI 的 Web Search 和 X Search 功能，使 LLM 能够实时搜索互联网和 X(Twitter) 平台内容。

## 功能

- **Web Search** (`xai_web_search`): 实时搜索互联网网页，获取最新信息
- **X Search** (`xai_x_search`): 搜索 X(Twitter) 平台内容，分析社交媒体趋势

## 安装

1. 将插件文件夹放入 AstrBot 的 `data/plugins` 目录
2. 重启 AstrBot 或热重载插件
3. 在 WebUI 插件配置中设置 XAI API Key

## 配置

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `xai_api_key` | "" | XAI API Key，从 [console.x.ai](https://console.x.ai) 获取 |
| `default_model` | `grok-4-1-fast-reasoning` | 默认模型，支持 `grok-4-1-fast-reasoning` 或 `grok-4-1-reasoning` |
| `timeout` | 60 | API 请求超时时间（秒） |
| `http_proxy` | "" | HTTP 代理地址，例如：`http://127.0.0.1:7890` |
| `https_proxy` | "" | HTTPS 代理地址，默认与 `http_proxy` 相同 |
| `system_prompt` | 见说明 | 系统提示词，用于指导模型如何使用搜索工具 |

## 工具说明

### xai_web_search

实时搜索互联网网页。

**参数：**
- `query` (string, 必需): 搜索关键词或问题
- `allowed_domains` (array[string]): 限定搜索域名（最多5个）
- `excluded_domains` (array[string]): 排除域名（最多5个，不能与 allowed_domains 同时使用）
- `enable_image_understanding` (boolean): 启用图片理解

**使用示例：**
```
搜索最新的 AI 发展动态
```

### xai_x_search

搜索 X(Twitter) 平台内容。

**参数：**
- `query` (string, 必需): 搜索关键词
- `allowed_x_handles` (array[string]): 限定 X 账号（最多10个）
- `excluded_x_handles` (array[string]): 排除 X 账号（最多10个）
- `from_date` (string): 开始日期（ISO8601，如 2025-01-01）
- `to_date` (string): 结束日期（ISO8601）
- `enable_image_understanding` (boolean): 启用图片理解
- `enable_video_understanding` (boolean): 启用视频理解

**使用示例：**
```
搜索 elonmusk 最近关于 AI 的发言
```

## 依赖

- `aiohttp>=3.8.0`

## 支持平台

所有 AstrBot 支持的平台：
- aiocqhttp (OneBot v11)
- qq_official (QQ 官方接口)
- telegram
- wecom (企业微信)
- lark (飞书)
- dingtalk (钉钉)
- discord
- slack
- kook
- vocechat
- weixin_official_account (微信公众号)
- satori
- misskey
- line

## 注意事项

1. 需要有效的 XAI API Key
2. 搜索工具可能会产生额外费用
3. 请遵守 XAI 的使用条款和限制

## 参考

- [XAI 开发者文档](https://docs.x.ai)
- [XAI Console](https://console.x.ai)