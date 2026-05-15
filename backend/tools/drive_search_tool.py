"""
TailorTalk AI – DriveSearchTool (compatible with langchain-core ≥1.4)
"""
from __future__ import annotations

import json
from typing import Any, Optional, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from services.drive_service import get_drive_service
from utils.logger import get_logger

logger = get_logger(__name__)


class DriveSearchInput(BaseModel):
    """Input schema for the DriveSearchTool."""

    query: str = Field(
        description=(
            "A Google Drive API 'q' parameter query string. "
            "Examples:\n"
            "  name contains 'report'\n"
            "  mimeType='application/pdf'\n"
            "  fullText contains 'marketing'\n"
            "  modifiedTime > '2025-04-01T00:00:00'\n"
            "  name contains 'invoice' and mimeType='application/pdf'\n"
            "Pass empty string '' to list the most recently modified files."
        )
    )
    page_size: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Maximum number of results to return (1-50).",
    )
    order_by: str = Field(
        default="modifiedTime desc",
        description="Sort order: 'modifiedTime desc', 'createdTime desc', 'name'.",
    )
    page_token: Optional[str] = Field(
        default=None,
        description="Pagination token for fetching the next page.",
    )


class DriveSearchTool(BaseTool):
    """Search Google Drive using files.list API with a q-parameter query string."""

    name: str = "drive_search"
    description: str = (
        "Search for files in Google Drive. Call this whenever the user wants to "
        "find, search, list, or discover any files. "
        "Build the `query` argument as a valid Drive API q-parameter string.\n"
        "MIME types reference:\n"
        "  PDF: application/pdf\n"
        "  Google Doc: application/vnd.google-apps.document\n"
        "  Google Sheet: application/vnd.google-apps.spreadsheet\n"
        "  Google Slides: application/vnd.google-apps.presentation\n"
        "  Word: application/vnd.openxmlformats-officedocument.wordprocessingml.document\n"
        "  Excel: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet\n"
        "  Image JPEG: image/jpeg\n"
        "  Image PNG: image/png\n"
        "Use operators: name contains, mimeType=, fullText contains, "
        "modifiedTime >, createdTime >, starred=true"
    )
    args_schema: Type[BaseModel] = DriveSearchInput
    return_direct: bool = False

    def _run(
        self,
        query: str,
        page_size: int = 10,
        order_by: str = "modifiedTime desc",
        page_token: Optional[str] = None,
    ) -> str:
        """Execute Drive search and return JSON string."""
        logger.info("DriveSearchTool._run", query=query, page_size=page_size)
        drive = get_drive_service()
        result = drive.search_files(
            query=query,
            page_size=page_size,
            order_by=order_by,
            page_token=page_token,
        )
        logger.info("DriveSearchTool result", total=result.get("total", 0))
        # Return as JSON string so LangGraph can pass it as ToolMessage content
        return json.dumps(result, default=str)

    async def _arun(
        self,
        query: str,
        page_size: int = 10,
        order_by: str = "modifiedTime desc",
        page_token: Optional[str] = None,
    ) -> str:
        """Async – delegates to sync implementation."""
        return self._run(query=query, page_size=page_size, order_by=order_by, page_token=page_token)


def get_drive_search_tool() -> DriveSearchTool:
    return DriveSearchTool()
