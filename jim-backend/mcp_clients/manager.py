"""MCP Client Manager — connects to available MCP servers for calendar, email, messages, etc."""

import json
from pathlib import Path
from typing import Any

import structlog

from .workmail_client import WorkMailClient

logger = structlog.get_logger()


class MCPClientManager:
    """Manages connections to data sources (WorkMail, calendar, etc.)."""

    def __init__(self):
        self.clients: dict[str, Any] = {}
        self.workmail: WorkMailClient | None = None
        self._discover_servers()

    def _discover_servers(self):
        """Discover and connect to available MCP servers."""
        config_paths = [
            Path.home() / "Library/Application Support/Claude/claude_desktop_config.json",
            Path.home() / ".claude" / "mcp_servers.json",
        ]

        for path in config_paths:
            if path.exists():
                try:
                    config = json.loads(path.read_text())
                    servers = config.get("mcpServers", {})
                    for name, server_config in servers.items():
                        self.clients[name] = server_config
                        logger.info("mcp.discovered", server=name)

                        # Auto-connect WorkMail if configured
                        if name == "workmail" and server_config.get("env"):
                            env = server_config["env"]
                            ews_url = env.get("WORKMAIL_EWS_URL", "")
                            email = env.get("WORKMAIL_EMAIL", "")
                            password = env.get("WORKMAIL_PASSWORD", "")
                            if ews_url and email and password:
                                try:
                                    self.workmail = WorkMailClient(ews_url, email, password)
                                    logger.info("mcp.workmail_connected", email=email)
                                except Exception as e:
                                    logger.error("mcp.workmail_error", error=str(e))
                except Exception as e:
                    logger.warning("mcp.config_error", path=str(path), error=str(e))

    async def gather_context(self, query: str) -> dict[str, Any]:
        """Gather relevant context from data sources based on the query."""
        context = {}

        # Use WorkMail for email and calendar
        if self.workmail and self.workmail.connected:
            try:
                email_data = await self.workmail.get_email_context(query)
                if email_data:
                    context["email_data"] = email_data
            except Exception as e:
                logger.warning("mcp.workmail_fetch_error", error=str(e))

        return context

    def list_available(self) -> list[dict[str, str]]:
        """List all available servers and their connection status."""
        result = []
        for name in self.clients:
            status = "discovered"
            if name == "workmail" and self.workmail and self.workmail.connected:
                status = "connected"
            result.append({"name": name, "status": status})
        return result
