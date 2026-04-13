"""Workspace manager — manages working folders, reads CLAUDE.md instructions, indexes documents."""

import mimetypes
import os
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()

# File types Jimmy can read from working folders
READABLE_EXTENSIONS = {
    # Text/docs
    ".txt", ".md", ".markdown", ".rst", ".csv", ".tsv", ".json", ".yaml", ".yml",
    ".xml", ".html", ".htm", ".log", ".ini", ".cfg", ".conf", ".toml",
    # Code
    ".py", ".js", ".ts", ".swift", ".java", ".go", ".rs", ".rb", ".sh", ".bash",
    ".sql", ".r", ".c", ".cpp", ".h", ".hpp", ".cs",
    # Office (metadata only — content extraction requires libraries)
    ".docx", ".xlsx", ".pptx", ".pdf",
}

# Max file size to read into context (256KB)
MAX_FILE_SIZE = 256 * 1024

CLAUDE_MD_NAMES = ["CLAUDE.md", "claude.md", ".claude.md"]


class Workspace:
    """Represents a single working folder with optional CLAUDE.md instructions."""

    def __init__(self, path: Path, alias: str | None = None):
        self.path = path.expanduser().resolve()
        self.alias = alias or self.path.name
        self.instructions: str | None = None
        self._load_instructions()

    def _load_instructions(self):
        """Load CLAUDE.md instructions if present in the workspace root."""
        for name in CLAUDE_MD_NAMES:
            claude_md = self.path / name
            if claude_md.is_file():
                try:
                    self.instructions = claude_md.read_text(encoding="utf-8")
                    logger.info(
                        "workspace.instructions_loaded",
                        workspace=self.alias,
                        file=name,
                        length=len(self.instructions),
                    )
                except Exception as e:
                    logger.warning("workspace.instructions_error", file=str(claude_md), error=str(e))
                return
        logger.info("workspace.no_instructions", workspace=self.alias)

    def list_files(self, recursive: bool = True, max_depth: int = 5) -> list[dict[str, Any]]:
        """List readable files in the workspace."""
        files = []
        for item in self._walk(self.path, depth=0, max_depth=max_depth, recursive=recursive):
            files.append(item)
        return files

    def _walk(self, directory: Path, depth: int, max_depth: int, recursive: bool) -> list[dict]:
        results = []
        if depth > max_depth:
            return results
        try:
            for entry in sorted(directory.iterdir()):
                # Skip hidden dirs/files and common noise
                if entry.name.startswith(".") or entry.name in {
                    "__pycache__", "node_modules", ".git", ".venv", "venv",
                    "build", "dist", ".DS_Store",
                }:
                    continue
                if entry.is_file() and entry.suffix.lower() in READABLE_EXTENSIONS:
                    try:
                        stat = entry.stat()
                        results.append({
                            "path": str(entry),
                            "relative": str(entry.relative_to(self.path)),
                            "name": entry.name,
                            "extension": entry.suffix.lower(),
                            "size": stat.st_size,
                            "modified": stat.st_mtime,
                        })
                    except OSError:
                        pass
                elif entry.is_dir() and recursive:
                    results.extend(self._walk(entry, depth + 1, max_depth, recursive))
        except PermissionError:
            logger.warning("workspace.permission_denied", path=str(directory))
        return results

    def read_file(self, relative_path: str) -> str | None:
        """Read a file from the workspace by relative path."""
        target = (self.path / relative_path).resolve()
        # Security: ensure the file is within the workspace
        if not str(target).startswith(str(self.path)):
            logger.warning("workspace.path_escape", requested=relative_path)
            return None
        if not target.is_file():
            return None
        if target.stat().st_size > MAX_FILE_SIZE:
            logger.warning("workspace.file_too_large", path=relative_path, size=target.stat().st_size)
            return f"[File too large to read: {target.stat().st_size} bytes]"
        try:
            return target.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            logger.warning("workspace.read_error", path=relative_path, error=str(e))
            return None

    def search_files(self, query: str) -> list[dict[str, Any]]:
        """Search file names and contents for a query string."""
        query_lower = query.lower()
        results = []
        for file_info in self.list_files():
            # Name match
            if query_lower in file_info["name"].lower():
                results.append({**file_info, "match_type": "filename"})
                continue
            # Content match (only for small text files)
            if file_info["size"] < MAX_FILE_SIZE and file_info["extension"] not in {".docx", ".xlsx", ".pptx", ".pdf"}:
                content = self.read_file(file_info["relative"])
                if content and query_lower in content.lower():
                    # Find the matching line for context
                    for i, line in enumerate(content.split("\n")):
                        if query_lower in line.lower():
                            results.append({
                                **file_info,
                                "match_type": "content",
                                "match_line": i + 1,
                                "match_context": line.strip()[:200],
                            })
                            break
        return results

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "alias": self.alias,
            "has_instructions": self.instructions is not None,
            "file_count": len(self.list_files()),
        }


class WorkspaceManager:
    """Manages multiple working folders for Jimmy."""

    def __init__(self, config_path: Path | None = None):
        self.workspaces: dict[str, Workspace] = {}
        self._config_path = config_path or Path.home() / ".jim" / "workspaces.json"
        self._load_config()

    def _load_config(self):
        """Load workspace configuration from disk."""
        if self._config_path.is_file():
            import json
            try:
                config = json.loads(self._config_path.read_text())
                for entry in config.get("workspaces", []):
                    path = Path(entry["path"])
                    if path.is_dir():
                        alias = entry.get("alias")
                        ws = Workspace(path, alias=alias)
                        self.workspaces[ws.alias] = ws
                        logger.info("workspace.loaded", alias=ws.alias, path=str(ws.path))
                    else:
                        logger.warning("workspace.path_missing", path=entry["path"])
            except Exception as e:
                logger.warning("workspace.config_error", error=str(e))

    def _save_config(self):
        """Persist workspace configuration to disk."""
        import json
        self._config_path.parent.mkdir(parents=True, exist_ok=True)
        config = {
            "workspaces": [
                {"path": str(ws.path), "alias": ws.alias}
                for ws in self.workspaces.values()
            ]
        }
        self._config_path.write_text(json.dumps(config, indent=2))

    def add_workspace(self, path: str, alias: str | None = None) -> Workspace:
        """Add a working folder."""
        p = Path(path).expanduser().resolve()
        if not p.is_dir():
            raise ValueError(f"Path does not exist or is not a directory: {path}")
        ws = Workspace(p, alias=alias)
        self.workspaces[ws.alias] = ws
        self._save_config()
        logger.info("workspace.added", alias=ws.alias, path=str(ws.path))
        return ws

    def remove_workspace(self, alias: str) -> bool:
        """Remove a working folder by alias."""
        if alias in self.workspaces:
            del self.workspaces[alias]
            self._save_config()
            logger.info("workspace.removed", alias=alias)
            return True
        return False

    def get_all_instructions(self) -> str:
        """Collect all CLAUDE.md instructions from all workspaces into a single string."""
        parts = []
        for ws in self.workspaces.values():
            if ws.instructions:
                parts.append(f"## Instructions from workspace: {ws.alias}\n\n{ws.instructions}")
        return "\n\n---\n\n".join(parts) if parts else ""

    def get_workspace_context(self) -> str:
        """Build a context string describing available workspaces and their contents."""
        if not self.workspaces:
            return ""
        parts = ["You have access to the following working folders and their files:"]
        for ws in self.workspaces.values():
            files = ws.list_files()
            parts.append(f"\n📁 Workspace: {ws.alias} ({ws.path})")
            parts.append(f"   Total files: {len(files)}")
            if ws.instructions:
                parts.append("   Has CLAUDE.md instructions: yes")
            # Show all files grouped by directory
            if files:
                parts.append("   File listing:")
                for f in files[:100]:  # cap at 100 files per workspace
                    size_kb = f["size"] / 1024
                    parts.append(f"   - {f['relative']} ({size_kb:.1f} KB)")
                if len(files) > 100:
                    parts.append(f"   ... and {len(files) - 100} more files")
        parts.append(
            "\nYou can reference these files by their relative path. "
            "If the user asks about file contents, you have awareness of what exists "
            "and can describe the workspace structure."
        )
        return "\n".join(parts)

    def search_all(self, query: str) -> list[dict[str, Any]]:
        """Search across all workspaces."""
        results = []
        for ws in self.workspaces.values():
            for match in ws.search_files(query):
                match["workspace"] = ws.alias
                results.append(match)
        return results

    def read_file(self, workspace_alias: str, relative_path: str) -> str | None:
        """Read a file from a specific workspace."""
        ws = self.workspaces.get(workspace_alias)
        if not ws:
            return None
        return ws.read_file(relative_path)

    def list_all(self) -> list[dict[str, Any]]:
        """List all workspaces and their metadata."""
        return [ws.to_dict() for ws in self.workspaces.values()]
