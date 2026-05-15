"""
TailorTalk AI – Google Drive Service
Handles all interaction with Google Drive API using a Service Account.
Supports recursive subfolder search, fullText, mimeType, name, and date filters.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from tenacity import retry, stop_after_attempt, wait_exponential

from utils.config import get_settings
from utils.logger import get_logger

logger = get_logger(__name__)

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

MIME_LABELS: dict[str, str] = {
    "application/vnd.google-apps.document": "Google Doc",
    "application/vnd.google-apps.spreadsheet": "Google Sheet",
    "application/vnd.google-apps.presentation": "Google Slides",
    "application/vnd.google-apps.form": "Google Form",
    "application/vnd.google-apps.folder": "Folder",
    "application/pdf": "PDF",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "Word Doc",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "Excel Sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "PowerPoint",
    "image/jpeg": "JPEG Image",
    "image/png": "PNG Image",
    "image/gif": "GIF Image",
    "text/plain": "Text File",
    "text/csv": "CSV File",
    "application/zip": "ZIP Archive",
}

MIME_ICONS: dict[str, str] = {
    "application/vnd.google-apps.document": "📄",
    "application/vnd.google-apps.spreadsheet": "📊",
    "application/vnd.google-apps.presentation": "📽️",
    "application/vnd.google-apps.form": "📋",
    "application/vnd.google-apps.folder": "📁",
    "application/pdf": "📕",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "📝",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "📈",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "🎯",
    "image/jpeg": "🖼️",
    "image/png": "🖼️",
    "text/plain": "📃",
    "text/csv": "📊",
}


class DriveService:
    """Singleton wrapper around Google Drive API v3."""

    _instance: "DriveService | None" = None

    def __new__(cls) -> "DriveService":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        settings = get_settings()
        creds_path = settings.service_account_path

        if creds_path.exists():
            credentials = service_account.Credentials.from_service_account_file(
                str(creds_path), scopes=SCOPES
            )
            self._service = build("drive", "v3", credentials=credentials, cache_discovery=False)
            logger.info("Google Drive service initialized", creds_path=str(creds_path))
        else:
            self._service = None
            logger.warning(
                "Service account file not found – Drive calls will return demo data",
                creds_path=str(creds_path),
            )
        self._initialized = True

    def reinitialize(self) -> None:
        """Force re-initialization (call after uploading new credentials)."""
        self._initialized = False
        DriveService._instance = None

    # ── Public API ──────────────────────────────────────────────────────────

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def search_files(
        self,
        query: str,
        folder_id: str | None = None,
        page_size: int = 20,
        order_by: str = "modifiedTime desc",
        page_token: str | None = None,
        include_subfolders: bool = True,
    ) -> dict[str, Any]:
        """
        Execute a Drive API files.list search.

        Parameters
        ----------
        query       : Drive `q` parameter string (name, mimeType, fullText, dates, etc.)
        folder_id   : Restrict search to this folder (and optionally children)
        page_size   : Max number of results (≤ 100)
        order_by    : Sort order string
        page_token  : Pagination token
        include_subfolders : If True, search recursively through all subfolders
        """
        settings = get_settings()
        effective_folder_id = folder_id or settings.google_drive_folder_id

        trash_clause = "trashed = false"

        if include_subfolders:
            # Use `in parents` with the root folder — this only gets direct children.
            # For recursive search across all subfolders, we collect all subfolder IDs first.
            all_folder_ids = self._get_all_subfolder_ids(effective_folder_id)
            if all_folder_ids:
                folder_clause = " or ".join(
                    f"'{fid}' in parents" for fid in all_folder_ids
                )
                folder_clause = f"({folder_clause})"
            else:
                folder_clause = f"'{effective_folder_id}' in parents"
        else:
            folder_clause = f"'{effective_folder_id}' in parents"

        if query and query.strip():
            full_query = f"({query}) and {folder_clause} and {trash_clause}"
        else:
            full_query = f"{folder_clause} and {trash_clause}"

        logger.info("Executing Drive search", query=full_query, page_size=page_size)

        if self._service is None:
            return self._demo_results(query)

        try:
            response = (
                self._service.files()
                .list(
                    q=full_query,
                    pageSize=min(page_size, 100),
                    orderBy=order_by,
                    pageToken=page_token,
                    fields=(
                        "nextPageToken, files("
                        "id, name, mimeType, size, "
                        "createdTime, modifiedTime, "
                        "owners, webViewLink, webContentLink, "
                        "thumbnailLink, description, "
                        "parents, starred, sharingUser"
                        ")"
                    ),
                    includeItemsFromAllDrives=True,
                    supportsAllDrives=True,
                )
                .execute()
            )

            files = [self._enrich_file(f) for f in response.get("files", [])]
            return {
                "files": files,
                "total": len(files),
                "next_page_token": response.get("nextPageToken"),
                "query_used": full_query,
                "demo_mode": False,
            }

        except HttpError as exc:
            logger.error("Drive API error", status=exc.status_code, reason=str(exc))
            if exc.status_code == 403:
                # Fallback: try without folder restriction if permission denied
                return self._search_without_folder(query, page_size, order_by, page_token)
            raise

    def _get_all_subfolder_ids(self, root_folder_id: str) -> list[str]:
        """Recursively collect all subfolder IDs under root_folder_id."""
        if self._service is None:
            return [root_folder_id]

        all_ids = [root_folder_id]
        queue = [root_folder_id]

        while queue:
            parent_id = queue.pop(0)
            try:
                resp = (
                    self._service.files()
                    .list(
                        q=f"'{parent_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false",
                        fields="files(id, name)",
                        pageSize=100,
                        includeItemsFromAllDrives=True,
                        supportsAllDrives=True,
                    )
                    .execute()
                )
                for folder in resp.get("files", []):
                    fid = folder["id"]
                    if fid not in all_ids:
                        all_ids.append(fid)
                        queue.append(fid)
            except HttpError:
                break  # If we can't list subfolders, stop recursion

        return all_ids

    def _search_without_folder(
        self,
        query: str,
        page_size: int,
        order_by: str,
        page_token: str | None,
    ) -> dict[str, Any]:
        """Fallback search without folder restriction."""
        full_query = f"({query}) and trashed = false" if query else "trashed = false"
        try:
            response = (
                self._service.files()
                .list(
                    q=full_query,
                    pageSize=min(page_size, 100),
                    orderBy=order_by,
                    pageToken=page_token,
                    fields="nextPageToken, files(id, name, mimeType, size, createdTime, modifiedTime, owners, webViewLink, webContentLink, thumbnailLink, description, starred)",
                    includeItemsFromAllDrives=True,
                    supportsAllDrives=True,
                )
                .execute()
            )
            files = [self._enrich_file(f) for f in response.get("files", [])]
            return {
                "files": files,
                "total": len(files),
                "next_page_token": response.get("nextPageToken"),
                "query_used": full_query,
                "demo_mode": False,
            }
        except HttpError as exc:
            logger.error("Fallback search also failed", error=str(exc))
            return self._demo_results(query)

    def get_file_metadata(self, file_id: str) -> dict[str, Any] | None:
        """Return enriched metadata for a single file."""
        if self._service is None:
            return None
        try:
            f = (
                self._service.files()
                .get(
                    fileId=file_id,
                    fields="id, name, mimeType, size, createdTime, modifiedTime, "
                    "owners, webViewLink, webContentLink, thumbnailLink, description, starred",
                    supportsAllDrives=True,
                )
                .execute()
            )
            return self._enrich_file(f)
        except HttpError as exc:
            logger.error("Drive get_file error", file_id=file_id, status=exc.status_code)
            return None

    @property
    def is_connected(self) -> bool:
        return self._service is not None

    # ── Helpers ─────────────────────────────────────────────────────────────

    @staticmethod
    def _enrich_file(f: dict) -> dict:
        """Add display-friendly fields to a raw Drive file object."""
        mime = f.get("mimeType", "")
        return {
            **f,
            "label": MIME_LABELS.get(mime, mime.split("/")[-1].capitalize()),
            "icon": MIME_ICONS.get(mime, "📄"),
            "size_human": _format_size(f.get("size")),
            "owner_name": (
                f["owners"][0].get("displayName", "Unknown")
                if f.get("owners")
                else "Unknown"
            ),
            "preview_url": f.get("webViewLink", ""),
            "download_url": f.get("webContentLink", ""),
        }

    @staticmethod
    def _demo_results(query: str) -> dict[str, Any]:
        """Return realistic demo data when no credentials are configured."""
        demo_files = [
            {
                "id": "demo_001",
                "name": "Q1 Financial Report 2025.pdf",
                "mimeType": "application/pdf",
                "label": "PDF",
                "icon": "📕",
                "modifiedTime": "2025-03-31T10:00:00.000Z",
                "createdTime": "2025-03-01T09:00:00.000Z",
                "size": "2048576",
                "size_human": "2.0 MB",
                "owner_name": "John Smith",
                "preview_url": "https://drive.google.com/file/d/demo_001/view",
                "download_url": "",
                "webViewLink": "https://drive.google.com/file/d/demo_001/view",
                "starred": False,
            },
            {
                "id": "demo_002",
                "name": "Sales Data April 2025.xlsx",
                "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "label": "Excel Sheet",
                "icon": "📈",
                "modifiedTime": "2025-04-30T15:30:00.000Z",
                "createdTime": "2025-04-01T08:00:00.000Z",
                "size": "512000",
                "size_human": "500 KB",
                "owner_name": "Sarah Johnson",
                "preview_url": "https://drive.google.com/file/d/demo_002/view",
                "download_url": "",
                "webViewLink": "https://drive.google.com/file/d/demo_002/view",
                "starred": True,
            },
            {
                "id": "demo_003",
                "name": "Marketing Strategy 2025.docx",
                "mimeType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "label": "Word Doc",
                "icon": "📝",
                "modifiedTime": "2025-05-10T11:00:00.000Z",
                "createdTime": "2025-01-15T10:00:00.000Z",
                "size": "1024000",
                "size_human": "1.0 MB",
                "owner_name": "Alice Chen",
                "preview_url": "https://drive.google.com/file/d/demo_003/view",
                "download_url": "",
                "webViewLink": "https://drive.google.com/file/d/demo_003/view",
                "starred": False,
            },
            {
                "id": "demo_004",
                "name": "Invoice INV-2025-042.pdf",
                "mimeType": "application/pdf",
                "label": "PDF",
                "icon": "📕",
                "modifiedTime": "2025-04-28T09:00:00.000Z",
                "createdTime": "2025-04-28T09:00:00.000Z",
                "size": "256000",
                "size_human": "250 KB",
                "owner_name": "Finance Team",
                "preview_url": "https://drive.google.com/file/d/demo_004/view",
                "download_url": "",
                "webViewLink": "https://drive.google.com/file/d/demo_004/view",
                "starred": False,
            },
            {
                "id": "demo_005",
                "name": "Product Roadmap Q2 2025",
                "mimeType": "application/vnd.google-apps.presentation",
                "label": "Google Slides",
                "icon": "📽️",
                "modifiedTime": "2025-05-14T16:00:00.000Z",
                "createdTime": "2025-04-01T10:00:00.000Z",
                "size": None,
                "size_human": "—",
                "owner_name": "Product Team",
                "preview_url": "https://docs.google.com/presentation/d/demo_005/edit",
                "download_url": "",
                "webViewLink": "https://docs.google.com/presentation/d/demo_005/edit",
                "starred": True,
            },
            {
                "id": "demo_006",
                "name": "Team Photo 2025.jpg",
                "mimeType": "image/jpeg",
                "label": "JPEG Image",
                "icon": "🖼️",
                "modifiedTime": "2025-02-14T12:00:00.000Z",
                "createdTime": "2025-02-14T12:00:00.000Z",
                "size": "3145728",
                "size_human": "3.0 MB",
                "owner_name": "HR Team",
                "preview_url": "https://drive.google.com/file/d/demo_006/view",
                "download_url": "",
                "webViewLink": "https://drive.google.com/file/d/demo_006/view",
                "starred": False,
            },
        ]
        return {
            "files": demo_files,
            "total": len(demo_files),
            "next_page_token": None,
            "query_used": query,
            "demo_mode": True,
        }


def _format_size(size_str: str | None) -> str:
    """Convert byte string to human-readable format."""
    if not size_str:
        return "—"
    try:
        size = int(size_str)
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
    except (ValueError, TypeError):
        return "—"


def get_drive_service() -> DriveService:
    return DriveService()
