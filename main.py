"""XAI Web Search 与 X Search 工具插件

为 AstrBot 提供 XAI 的 Web Search 和 X Search 能力，
使 LLM 能够实时搜索互联网网页和 X(Twitter) 平台内容。
"""

import aiohttp
from pydantic import Field
from pydantic.dataclasses import dataclass

from astrbot.api.star import Context, Star
from astrbot.api import logger
from astrbot.api import AstrBotConfig

from astrbot.core.agent.run_context import ContextWrapper
from astrbot.core.agent.tool import FunctionTool
from astrbot.core.astr_agent_context import AstrAgentContext

# XAI API 配置
XAI_API_BASE = "https://api.x.ai/v1"


@dataclass
class WebSearchTool(FunctionTool[AstrAgentContext]):
    """XAI Web Search 工具 - 实时搜索互联网网页"""

    name: str = "xai_web_search"
    description: str = """使用 XAI Web Search 工具实时搜索互联网网页，获取最新信息。
适用于需要获取当前事件、最新新闻、实时数据或任何可能随时间变化的信息。
工具会搜索相关网页并提取关键信息返回。"""
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词或问题，描述你想要查找的信息",
                },
                "allowed_domains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "（可选）限定只搜索特定域名，最多5个。例如：[\"wikipedia.org\", \"github.com\"]",
                },
                "excluded_domains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "（可选）排除特定域名，最多5个。不能与 allowed_domains 同时使用",
                },
                "enable_image_understanding": {
                    "type": "boolean",
                    "description": "（可选）启用图片理解功能，允许分析搜索中遇到的图片。默认：false",
                },
            },
            "required": ["query"],
        }
    )

    api_key: str = ""
    default_model: str = "grok-4-1-fast-reasoning"
    timeout: int = 60
    http_proxy: str = ""
    https_proxy: str = ""
    system_prompt: str = ""

    async def call(
        self, context: ContextWrapper[AstrAgentContext], **kwargs
    ):
        """执行 Web Search"""

        query = kwargs.get("query", "")
        if not query:
            return "错误：搜索关键词不能为空"

        # 构建工具配置
        tool_config = {"type": "web_search"}

        allowed_domains = kwargs.get("allowed_domains", [])
        excluded_domains = kwargs.get("excluded_domains", [])
        enable_image_understanding = kwargs.get("enable_image_understanding", False)

        # 处理域名过滤（allowed_domains 和 excluded_domains 不能同时使用）
        if allowed_domains and excluded_domains:
            return "错误：allowed_domains 和 excluded_domains 不能同时使用"

        if allowed_domains:
            # 限制最多5个
            allowed_domains = allowed_domains[:5]
            tool_config["filters"] = {"allowed_domains": allowed_domains}

        if excluded_domains:
            # 限制最多5个
            excluded_domains = excluded_domains[:5]
            tool_config["filters"] = {"excluded_domains": excluded_domains}

        if enable_image_understanding:
            tool_config["enable_image_understanding"] = True

        # 调用 XAI API
        try:
            result = await self._call_xai_api(query, tool_config)
            logger.info(f"Web Search 结果: {result}")
            return result
        except Exception as e:
            logger.error(f"Web Search 调用失败: {str(e)}")
            return f"搜索失败: {str(e)}"

    async def _call_xai_api(self, query: str, tool_config: dict) -> str:
        """调用 XAI Responses API"""

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        # 构建 input，包含 system 和 user 消息
        input_messages = []
        if self.system_prompt:
            input_messages.append(
                {"role": "system", "content": self.system_prompt}
            )
        input_messages.append({"role": "user", "content": query})

        payload = {
            "model": self.default_model,
            "input": input_messages,
            "tools": [tool_config],
        }

        timeout = aiohttp.ClientTimeout(total=self.timeout)

        # 获取代理设置
        proxy = self.https_proxy or self.http_proxy or None

        async with aiohttp.ClientSession(
            timeout=timeout, trust_env=False
        ) as session:
            async with session.post(
                f"{XAI_API_BASE}/responses",
                headers=headers,
                json=payload,
                proxy=proxy,
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"API 错误 (HTTP {response.status}): {error_text}")

                data = await response.json()

                # 提取输出文本
                output_text = ""
                if "output" in data:
                    for item in data["output"]:
                        if item.get("type") == "message" and "content" in item:
                            for content in item["content"]:
                                if content.get("type") == "output_text":
                                    output_text += content.get("text", "")

                # 提取引用来源
                citations = []
                if "output" in data:
                    for item in data["output"]:
                        if item.get("type") == "message" and "content" in item:
                            for content in item["content"]:
                                if (
                                    content.get("type") == "output_text"
                                    and "annotations" in content
                                ):
                                    for annotation in content["annotations"]:
                                        if annotation.get("type") == "url_citation":
                                            citation = {
                                                "title": annotation.get("title", ""),
                                                "url": annotation.get("url", ""),
                                            }
                                            if citation not in citations:
                                                citations.append(citation)

                # 构建结果字符串
                result = output_text if output_text else "未获取到搜索结果"

                if citations:
                    result += "\n\n📚 参考来源：\n"
                    for i, cite in enumerate(citations, 1):
                        title = cite.get("title", "未知标题")
                        url = cite.get("url", "")
                        result += f"{i}. {title}"
                        if url:
                            result += f" - {url}"
                        result += "\n"

                return result.strip()


@dataclass
class XSearchTool(FunctionTool[AstrAgentContext]):
    """XAI X Search 工具 - 搜索 X(Twitter) 平台内容"""

    name: str = "xai_x_search"
    description: str = """使用 XAI X Search 工具搜索 X(Twitter) 平台上的内容。
可以搜索关键词、获取特定用户的帖子、分析社交媒体趋势等。
支持按日期范围筛选，支持图片和视频理解。"""
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词或问题",
                },
                "allowed_x_handles": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "（可选）仅搜索特定 X 用户的帖子，最多10个账号。例如：[\"elonmusk\", \"xai\"]",
                },
                "excluded_x_handles": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "（可选）排除特定 X 用户的帖子，最多10个。不能与 allowed_x_handles 同时使用",
                },
                "from_date": {
                    "type": "string",
                    "description": "（可选）搜索开始日期，ISO8601 格式，例如：2025-01-01",
                },
                "to_date": {
                    "type": "string",
                    "description": "（可选）搜索结束日期，ISO8601 格式，例如：2025-12-31",
                },
                "enable_image_understanding": {
                    "type": "boolean",
                    "description": "（可选）启用图片理解功能，允许分析帖子中的图片。默认：false",
                },
                "enable_video_understanding": {
                    "type": "boolean",
                    "description": "（可选）启用视频理解功能，允许分析帖子中的视频。默认：false",
                },
            },
            "required": ["query"],
        }
    )

    api_key: str = ""
    default_model: str = "grok-4-1-fast-reasoning"
    timeout: int = 60
    http_proxy: str = ""
    https_proxy: str = ""
    system_prompt: str = ""

    async def call(
        self, context: ContextWrapper[AstrAgentContext], **kwargs
    ):
        """执行 X Search"""

        query = kwargs.get("query", "")
        if not query:
            return "错误：搜索关键词不能为空"

        # 构建工具配置
        tool_config = {"type": "x_search"}

        allowed_x_handles = kwargs.get("allowed_x_handles", [])
        excluded_x_handles = kwargs.get("excluded_x_handles", [])
        from_date = kwargs.get("from_date", "")
        to_date = kwargs.get("to_date", "")
        enable_image_understanding = kwargs.get("enable_image_understanding", False)
        enable_video_understanding = kwargs.get("enable_video_understanding", False)

        # 处理账号过滤（allowed_x_handles 和 excluded_x_handles 不能同时使用）
        if allowed_x_handles and excluded_x_handles:
            return "错误：allowed_x_handles 和 excluded_x_handles 不能同时使用"

        if allowed_x_handles:
            # 限制最多10个
            allowed_x_handles = allowed_x_handles[:10]
            tool_config["allowed_x_handles"] = allowed_x_handles

        if excluded_x_handles:
            # 限制最多10个
            excluded_x_handles = excluded_x_handles[:10]
            tool_config["excluded_x_handles"] = excluded_x_handles

        # 日期范围
        if from_date:
            tool_config["from_date"] = from_date
        if to_date:
            tool_config["to_date"] = to_date

        # 图片和视频理解
        if enable_image_understanding:
            tool_config["enable_image_understanding"] = True
        if enable_video_understanding:
            tool_config["enable_video_understanding"] = True

        # 调用 XAI API
        try:
            result = await self._call_xai_api(query, tool_config)
            logger.info(f"X Search 结果: {result}")
            return result
        except Exception as e:
            logger.error(f"X Search 调用失败: {str(e)}")
            return f"搜索失败: {str(e)}"

    async def _call_xai_api(self, query: str, tool_config: dict) -> str:
        """调用 XAI Responses API"""

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        # 构建 input，包含 system 和 user 消息
        input_messages = []
        if self.system_prompt:
            input_messages.append(
                {"role": "system", "content": self.system_prompt}
            )
        input_messages.append({"role": "user", "content": query})

        payload = {
            "model": self.default_model,
            "input": input_messages,
            "tools": [tool_config],
        }

        timeout = aiohttp.ClientTimeout(total=self.timeout)

        # 获取代理设置
        proxy = self.https_proxy or self.http_proxy or None

        async with aiohttp.ClientSession(
            timeout=timeout, trust_env=False
        ) as session:
            async with session.post(
                f"{XAI_API_BASE}/responses",
                headers=headers,
                json=payload,
                proxy=proxy,
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"API 错误 (HTTP {response.status}): {error_text}")

                data = await response.json()

                # 提取输出文本
                output_text = ""
                if "output" in data:
                    for item in data["output"]:
                        if item.get("type") == "message" and "content" in item:
                            for content in item["content"]:
                                if content.get("type") == "output_text":
                                    output_text += content.get("text", "")

                # 提取引用来源
                citations = []
                if "output" in data:
                    for item in data["output"]:
                        if item.get("type") == "message" and "content" in item:
                            for content in item["content"]:
                                if (
                                    content.get("type") == "output_text"
                                    and "annotations" in content
                                ):
                                    for annotation in content["annotations"]:
                                        if annotation.get("type") == "url_citation":
                                            citation = {
                                                "title": annotation.get("title", ""),
                                                "url": annotation.get("url", ""),
                                            }
                                            if citation not in citations:
                                                citations.append(citation)

                # 构建结果字符串
                result = output_text if output_text else "未获取到搜索结果"

                if citations:
                    result += "\n\n📚 参考来源：\n"
                    for i, cite in enumerate(citations, 1):
                        title = cite.get("title", "未知标题")
                        url = cite.get("url", "")
                        result += f"{i}. {title}"
                        if url:
                            result += f" - {url}"
                        result += "\n"

                return result.strip()


class XAISearchPlugin(Star):
    """XAI 搜索工具插件主类"""

    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.context = context
        self.config = config

        # 读取配置
        self.api_key = config.get("xai_api_key", "")
        self.default_model = config.get(
            "default_model", "grok-4-1-fast-reasoning"
        )
        self.timeout = config.get("timeout", 60)

        # 代理设置
        self.http_proxy = config.get("http_proxy", "")
        self.https_proxy = config.get("https_proxy", "") or self.http_proxy

        # 系统提示词
        self.system_prompt = config.get(
            "system_prompt",
            "You are a helpful AI assistant with access to real-time search capabilities. Use the search results to provide accurate, up-to-date information. Always cite your sources when providing information from web or X searches.",
        )

        if not self.api_key:
            logger.warning(
                "XAISearchPlugin: 未配置 xai_api_key，Web Search 和 X Search 工具将无法使用"
            )
        else:
            proxy_info = f"，代理: {self.http_proxy}" if self.http_proxy else "，无代理"
            logger.info(
                f"XAISearchPlugin: 插件已加载，使用模型: {self.default_model}{proxy_info}"
            )

            # 创建并注册工具
            web_search_tool = WebSearchTool(
                api_key=self.api_key,
                default_model=self.default_model,
                timeout=self.timeout,
                http_proxy=self.http_proxy,
                https_proxy=self.https_proxy,
                system_prompt=self.system_prompt,
            )
            x_search_tool = XSearchTool(
                api_key=self.api_key,
                default_model=self.default_model,
                timeout=self.timeout,
                http_proxy=self.http_proxy,
                https_proxy=self.https_proxy,
                system_prompt=self.system_prompt,
            )

            # 注册工具到 AstrBot
            self.context.add_llm_tools(web_search_tool, x_search_tool)
            logger.info("XAISearchPlugin: Web Search 和 X Search 工具已注册")

    async def terminate(self):
        """插件卸载时调用"""
        logger.info("XAISearchPlugin: 插件已卸载")