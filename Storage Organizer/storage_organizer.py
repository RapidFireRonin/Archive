from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from tkinter import BOTH, END, LEFT, RIGHT, TOP, VERTICAL, X, Y, BooleanVar, StringVar, Text, Tk, Toplevel, filedialog, messagebox
from tkinter import ttk
from urllib.parse import quote


APP_DIR = Path(__file__).resolve().parent
STATE_DIR = APP_DIR / "sessions"
STATE_DIR.mkdir(exist_ok=True)
LOG_DIR = APP_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
DOCTRINE_PATH = APP_DIR / "cleanup_doctrine.json"
DELETE_REVIEW_ROOT = Path.home() / "Desktop" / "Delete Review"
SYSTEM_PLAN_PATH = Path.home() / "Desktop" / "Cleanup System Plan.md"
SYSTEM_PLAN_JSON_PATH = Path.home() / "Desktop" / "Cleanup System Plan.json"
SYSTEM_PLAN_HTML_PATH = Path.home() / "Desktop" / "Cleanup System Plan.html"

APP_TITLE = "Cleanup Command Center"
MAX_ITEMS = 12000
MAX_DEPTH = 5

PROTECTED_HINTS = {
    "c:\\windows",
    "c:\\program files",
    "c:\\program files (x86)",
    "c:\\programdata",
    "c:\\recovery",
}

LOCAL_PERFORMANCE_MARKERS = {
    "steamapps",
    "steam library",
    "steamlibrary",
    "xboxgames",
    "epic games",
    "vortex mods",
}

PROJECT_MARKERS = {
    ".git",
    "package.json",
    "pyproject.toml",
    "requirements.txt",
    ".sln",
    ".csproj",
    "node_modules",
}

MEDIA_EXTS = {".mkv", ".mp4", ".mov", ".mp3", ".flac", ".wav", ".jpg", ".jpeg", ".png", ".heic", ".raw"}
DOC_EXTS = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".md", ".csv"}
ARCHIVE_EXTS = {".zip", ".7z", ".rar", ".tar", ".gz"}
INSTALLER_EXTS = {".exe", ".msi", ".iso", ".dmg"}

CONTEXTS = [
    {
        "id": "cpr-business",
        "name": "CPR Business",
        "aliases": ["cpr", "aed", "bls", "first aid", "aha", "red cross", "peninsula cpr", "hsi", "class roster", "student roster", "course completion"],
        "policy": "Business-sensitive. Organize cautiously. Prefer archive/storage destinations only after backup is confirmed.",
        "backup_required": True,
    },
    {
        "id": "software-games",
        "name": "Software / Games",
        "aliases": ["steam", "game", "xbox", "epic", "vortex", "mod", "driver", "installer", "setup", "iso"],
        "policy": "Installed games and GPU-heavy libraries stay local. Only loose installers or archives are organization candidates.",
        "backup_required": False,
    },
    {
        "id": "homelab",
        "name": "Homelab",
        "aliases": ["proxmox", "jellyfin", "docker", "nas", "nginx", "n8n", "server", "homelab"],
        "policy": "Keep configs, notes, diagrams, and exports together. Secrets need special handling.",
        "backup_required": False,
    },
    {
        "id": "personal",
        "name": "Personal",
        "aliases": ["personal", "family", "medical", "insurance", "resume", "tax", "beneficiary"],
        "policy": "Private documents should be reviewed before movement.",
        "backup_required": False,
    },
    {
        "id": "school",
        "name": "School / Learning",
        "aliases": ["school", "class", "course", "study", "training", "lesson"],
        "policy": "Keep coursework and related assets grouped by course/topic.",
        "backup_required": False,
    },
]


@dataclass
class ScanItem:
    id: str
    path: str
    parent: str
    name: str
    item_type: str
    depth: int
    size_bytes: int
    file_count: int
    folder_count: int
    extensions: dict[str, int]
    classification: str
    context: str
    risk: str
    recommendation: str
    rationale: str
    signals: list[str]
    decision: str = "unreviewed"
    note: str = ""


@dataclass
class MoveRow:
    action: str
    source: str
    dest: str
    reason: str
    risk: str
    approved: bool = False
    conflict: str = ""


def now_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def slug_for_path(path: str) -> str:
    digest = hashlib.sha1(path.lower().encode("utf-8")).hexdigest()[:12]
    name = re.sub(r"[^A-Za-z0-9]+", "-", Path(path).name or "root").strip("-") or "root"
    return f"{name}-{digest}.json"


def safe_name(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*]+', " - ", name).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned or "Unnamed"


def format_bytes(value: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    size = float(value or 0)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{value} B"


def default_doctrine() -> dict:
    return {
        "version": 1,
        "updated_at": now_stamp(),
        "mission": "Guided cleanup with Codex as reasoning layer and this app as scanner, memory, and safe executor.",
        "hard_rules": [
            "No permanent deletion from this app.",
            "Delete-worthy items are moved only to Desktop/Delete Review.",
            "Every executed action writes a JSONL manifest and undo PowerShell script.",
            "Preserve folder hierarchy unless the evidence strongly says files are loose standalone inbox items.",
            "Ask Garrett only for ambiguous decisions that materially change the action.",
            "Business/CPR records require backup confirmation before archival movement.",
            "Installed games, Steam libraries, Vortex mods, GPU-heavy game data, and launcher-managed folders stay local.",
            "Project/code folders stay together.",
        ],
        "storage_policy": {
            "source_of_truth": "NAS for stored/archive files unless a functional reason keeps them local.",
            "business_backup": "Business archive should be backed up to Google Drive Business in addition to NAS.",
            "local_exceptions": ["active Desktop work", "daily-use files", "GPU-heavy games", "installed applications", "launcher-managed libraries"],
        },
        "staging": {
            "organize_prefix": "Organized Staging - YYYYMMDD-HHMMSS",
            "delete_review_root": str(DELETE_REVIEW_ROOT),
            "needs_decision_prefix": "Needs Decision - YYYYMMDD-HHMMSS",
        },
        "naming": {
            "dated": "YYYY-MM-DD - Topic",
            "business": "YYYY-MM-DD - Client or Class - Document Type",
            "avoid": ["Misc", "Stuff", "New Folder"],
        },
        "learned_rules": [],
    }


def ensure_doctrine() -> dict:
    if not DOCTRINE_PATH.exists():
        DOCTRINE_PATH.write_text(json.dumps(default_doctrine(), indent=2), encoding="utf-8")
    try:
        return json.loads(DOCTRINE_PATH.read_text(encoding="utf-8"))
    except Exception:
        doctrine = default_doctrine()
        DOCTRINE_PATH.write_text(json.dumps(doctrine, indent=2), encoding="utf-8")
        return doctrine


def append_activity(action: str, details: dict) -> None:
    record = {"ts": now_stamp(), "action": action, **details}
    with (LOG_DIR / "activity.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=True) + "\n")


def delete_review_destination(source: Path) -> Path:
    try:
        resolved = source.resolve()
    except OSError:
        resolved = source
    drive = resolved.drive.replace(":", "") or "unknown-drive"
    parts = [safe_name(part) for part in resolved.parts if part not in {resolved.anchor, resolved.drive, "\\", "/"}]
    return DELETE_REVIEW_ROOT / datetime.now().strftime("%Y-%m-%d") / drive / Path(*parts)


def default_system_plan() -> dict:
    return {
        "version": 1,
        "updated_at": now_stamp(),
        "mission": "Intended whole-system command, storage, automation, and cleanup architecture. Actual folders/devices are populated section by section as projects are scanned, planned, and executed.",
        "global_policy": {
            "stored_files": "NAS is the preferred long-term home unless a functional reason keeps data local.",
            "local_exceptions": ["GPU-heavy games", "installed apps", "launcher libraries", "active desktop work", "daily-use front-facing files"],
            "delete_policy": f"No permanent deletion. Candidates are staged at {DELETE_REVIEW_ROOT}.",
            "business_policy": "Business archive should live on NAS and be backed up to Google Drive Business.",
        },
        "system_domains": {
            "command_pc": {
                "label": "Command PC",
                "intent": "Daily control station, active work, front-facing tools, local performance workloads, and Codex-operated cleanup.",
                "children": ["Desktop", "Downloads", "Documents", "local game/performance libraries", "Cleanup Command Center"],
            },
            "nas": {
                "label": "NAS",
                "intent": "Primary long-term storage source of truth for archived files, media, business archive, shared documents, and network-accessible libraries.",
                "children": ["Business Archive", "Personal Archive", "Media", "Software Installers", "Backups"],
            },
            "homelab": {
                "label": "Homelab / Proxmox",
                "intent": "NUC server running Proxmox, Docker/app VMs, dashboards, n8n automation, Jellyfin, RomM, and infrastructure services.",
                "children": ["Proxmox", "docker01", "GUI VM home/", "n8n", "Jellyfin", "RomM", "Nginx Proxy Manager"],
            },
            "backup_cloud": {
                "label": "Business Google Drive",
                "intent": "Secondary backup target for business archive and critical business records after NAS organization.",
                "children": ["CPR Business Archive", "business-critical documents"],
            },
            "remote_access": {
                "label": "Remote Access",
                "intent": "Tailscale, Sunshine/Moonlight, SSH, SMB/NFS, and browser shortcuts that make the whole system reachable from trusted devices.",
                "children": ["Tailscale", "SSH", "SMB/NFS", "Sunshine", "home/ dashboard"],
            },
            "automation": {
                "label": "Automation Layer",
                "intent": "n8n, scheduled jobs, monitoring, alerts, and safe execution hooks that automate routine homelab and cleanup tasks.",
                "children": ["n8n workflows", "scheduled maintenance", "alerts", "cleanup evidence exports"],
            },
        },
        "sections": {},
    }


def load_system_plan() -> dict:
    if not SYSTEM_PLAN_JSON_PATH.exists():
        plan = default_system_plan()
        SYSTEM_PLAN_JSON_PATH.write_text(json.dumps(plan, indent=2), encoding="utf-8")
        write_system_plan_markdown(plan)
        return plan
    try:
        return json.loads(SYSTEM_PLAN_JSON_PATH.read_text(encoding="utf-8"))
    except Exception:
        plan = default_system_plan()
        SYSTEM_PLAN_JSON_PATH.write_text(json.dumps(plan, indent=2), encoding="utf-8")
        write_system_plan_markdown(plan)
        return plan


def write_system_plan_markdown(plan: dict) -> None:
    sections = plan.get("sections", {})
    lines = [
        "# Cleanup System Plan",
        "",
        f"Updated: {plan.get('updated_at', now_stamp())}",
        "",
        "## Operating Policy",
        "",
    ]
    for key, value in plan.get("global_policy", {}).items():
        if isinstance(value, list):
            lines.append(f"- {key}: {', '.join(value)}")
        else:
            lines.append(f"- {key}: {value}")
    lines.extend(["", "## Visual Hierarchy", "", "```mermaid", "flowchart TD", '  root["Cleanup System"]'])
    domains = plan.get("system_domains", {})
    for domain_id, domain in domains.items():
        domain_node = f"d_{re.sub(r'[^A-Za-z0-9_]', '_', domain_id)}"
        label = str(domain.get("label", domain_id)).replace('"', "'")
        intent = str(domain.get("intent", "")).replace('"', "'")
        lines.append(f'  root --> {domain_node}["{label}"]')
        if intent:
            lines.append(f'  {domain_node} --> {domain_node}_intent["{intent[:90]}"]')
        for child_index, child in enumerate(domain.get("children", [])[:8]):
            child_node = f"{domain_node}_c{child_index}"
            safe_child = str(child).replace('"', "'")
            lines.append(f'  {domain_node} --> {child_node}["{safe_child}"]')
    if not sections:
        lines.append('  root --> empty["No cleanup sections scanned yet"]')
    for index, (section_id, section) in enumerate(sorted(sections.items(), key=lambda pair: pair[1].get("path", pair[0]))):
        node = f"s{index}"
        label = section.get("label") or Path(section.get("path", section_id)).name or section_id
        state = section.get("state", "scanned")
        domain = section.get("domain", "command_pc")
        domain_node = f"d_{re.sub(r'[^A-Za-z0-9_]', '_', domain)}"
        parent = domain_node if domain in domains else "root"
        lines.append(f'  {parent} --> {node}["{label}<br/>{state}"]')
        counts = section.get("counts", {})
        if counts:
            lines.append(f'  {node} --> {node}files["{counts.get("files", 0)} files / {counts.get("folders", 0)} folders"]')
        for child_index, child in enumerate(section.get("roles", [])[:4]):
            child_node = f"{node}r{child_index}"
            safe_child = str(child).replace('"', "'")
            lines.append(f'  {node} --> {child_node}["{safe_child}"]')
        for child_index, child in enumerate(section.get("children", [])[:10]):
            child_node = f"{node}c{child_index}"
            name = str(child.get("name", "section")).replace('"', "'")
            role = str(child.get("role", "review")).replace('"', "'")
            state = str(child.get("state", "unreviewed")).replace('"', "'")
            lines.append(f'  {node} --> {child_node}["{name}<br/>{role}<br/>{state}"]')
    lines.extend(["```", "", "## Sections", ""])
    if domains:
        lines.extend(["## Intended System Domains", ""])
        for domain in domains.values():
            lines.extend(
                [
                    f"### {domain.get('label', '')}",
                    f"- Intent: {domain.get('intent', '')}",
                    f"- Expected children: {', '.join(domain.get('children', []))}",
                    "",
                ]
            )
    if not sections:
        lines.append("No sections have been scanned yet.")
    for section in sorted(sections.values(), key=lambda item: item.get("path", "")):
        lines.extend(
            [
                f"### {section.get('label') or Path(section.get('path', '')).name}",
                f"- Path: `{section.get('path', '')}`",
                f"- State: {section.get('state', 'scanned')}",
                f"- Last touched: {section.get('updated_at', '')}",
                f"- Fit in plan: {section.get('fit', 'Not classified yet.')}",
                f"- Recommendation: {section.get('recommendation', 'Pending review.')}",
                f"- Evidence: {section.get('evidence', 'No evidence exported yet.')}",
                "",
            ]
        )
        for child in section.get("children", []):
            lines.extend(
                [
                    f"- Child: `{child.get('name', '')}`",
                    f"  Role: {child.get('role', 'review')} | State: {child.get('state', 'unreviewed')} | Path: `{child.get('path', '')}`",
                ]
            )
        if section.get("children"):
            lines.append("")
    SYSTEM_PLAN_PATH.write_text("\n".join(lines), encoding="utf-8")
    write_system_plan_html(plan, "\n".join(lines))


def write_system_plan_html(plan: dict, markdown_text: str = "") -> None:
    sections = plan.get("sections", {})
    domains = plan.get("system_domains", {})
    mermaid_lines = ["flowchart TD", '  root["Cleanup System"]']
    for domain_id, domain in domains.items():
        domain_node = f"d_{re.sub(r'[^A-Za-z0-9_]', '_', domain_id)}"
        label = str(domain.get("label", domain_id)).replace('"', "'")
        mermaid_lines.append(f'  root --> {domain_node}["{label}"]')
        for child_index, child in enumerate(domain.get("children", [])[:8]):
            child_node = f"{domain_node}_c{child_index}"
            safe_child = str(child).replace('"', "'")
            mermaid_lines.append(f'  {domain_node} --> {child_node}["{safe_child}"]')
    for index, (section_id, section) in enumerate(sorted(sections.items(), key=lambda pair: pair[1].get("path", pair[0]))):
        node = f"s{index}"
        label = (section.get("label") or Path(section.get("path", section_id)).name or section_id).replace('"', "'")
        state = str(section.get("state", "scanned")).replace('"', "'")
        domain = section.get("domain", "command_pc")
        parent = f"d_{re.sub(r'[^A-Za-z0-9_]', '_', domain)}" if domain in domains else "root"
        mermaid_lines.append(f'  {parent} --> {node}["{label}<br/>{state}"]')
        for child_index, child in enumerate(section.get("children", [])[:10]):
            child_node = f"{node}_c{child_index}"
            name = str(child.get("name", "section")).replace('"', "'")
            role = str(child.get("role", "review")).replace('"', "'")
            mermaid_lines.append(f'  {node} --> {child_node}["{name}<br/>{role}"]')
    mermaid_text = "\n".join(mermaid_lines)

    domain_cards = []
    for domain_id, domain in domains.items():
        children = "".join(f"<li>{html.escape(str(child))}</li>" for child in domain.get("children", []))
        domain_cards.append(
            f"""
            <section class="card domain">
              <h2>{html.escape(str(domain.get('label', domain_id)))}</h2>
              <p>{html.escape(str(domain.get('intent', '')))}</p>
              <ul>{children}</ul>
            </section>
            """
        )
    section_cards = []
    for section in sorted(sections.values(), key=lambda item: item.get("path", "")):
        child_rows = "".join(
            f"<li><strong>{html.escape(str(child.get('name', '')))}</strong> "
            f"<span>{html.escape(str(child.get('role', 'review')))} / {html.escape(str(child.get('state', 'unreviewed')))}</span></li>"
            for child in section.get("children", [])
        )
        section_cards.append(
            f"""
            <section class="card section">
              <h2>{html.escape(str(section.get('label', 'Section')))}</h2>
              <p class="state">{html.escape(str(section.get('state', '')))}</p>
              <p>{html.escape(str(section.get('fit', '')))}</p>
              <p>{html.escape(str(section.get('recommendation', '')))}</p>
              <code>{html.escape(str(section.get('path', '')))}</code>
              <ul>{child_rows}</ul>
            </section>
            """
        )
    html_text = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Cleanup System Plan</title>
  <script type="module">
    import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
    mermaid.initialize({{ startOnLoad: true, theme: 'base', flowchart: {{ curve: 'basis', nodeSpacing: 50, rankSpacing: 80 }} }});
  </script>
  <style>
    body {{ margin: 0; font-family: Segoe UI, Arial, sans-serif; background: #f5f7fb; color: #172033; }}
    header {{ padding: 22px 28px; background: #172033; color: white; }}
    header h1 {{ margin: 0 0 4px; font-size: 26px; }}
    header p {{ margin: 0; opacity: .82; }}
    main {{ padding: 22px; display: grid; gap: 20px; }}
    .map {{ background: white; border: 1px solid #d9dfeb; border-radius: 8px; padding: 18px; overflow: auto; min-height: 420px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; }}
    .card {{ background: white; border: 1px solid #d9dfeb; border-radius: 8px; padding: 16px; box-shadow: 0 1px 2px rgba(23,32,51,.05); }}
    .card h2 {{ margin: 0 0 8px; font-size: 17px; }}
    .card p {{ margin: 6px 0; line-height: 1.35; }}
    .state {{ display: inline-block; padding: 2px 7px; border-radius: 999px; background: #e7eefc; color: #173b7a; font-size: 12px; }}
    ul {{ padding-left: 18px; margin: 10px 0 0; }}
    li {{ margin: 4px 0; }}
    code {{ display: block; white-space: pre-wrap; background: #f0f3f8; padding: 7px; border-radius: 6px; font-size: 12px; }}
  </style>
</head>
<body>
  <header>
    <h1>Cleanup System Plan</h1>
    <p>Updated {html.escape(str(plan.get('updated_at', now_stamp())))}. This is the intended command, storage, homelab, backup, remote access, and automation architecture.</p>
  </header>
  <main>
    <section class="map">
      <pre class="mermaid">
{html.escape(mermaid_text)}
      </pre>
    </section>
    <section>
      <h2>System Domains</h2>
      <div class="grid">{''.join(domain_cards)}</div>
    </section>
    <section>
      <h2>Scanned Sections</h2>
      <div class="grid">{''.join(section_cards) or '<section class="card"><p>No sections scanned yet.</p></section>'}</div>
    </section>
  </main>
</body>
</html>
"""
    SYSTEM_PLAN_HTML_PATH.write_text(html_text, encoding="utf-8")


def update_system_plan_section(root_path: str, summary: dict, state: str, recommendation: str, evidence: str = "") -> None:
    if not root_path:
        return
    path = str(Path(root_path))
    plan = load_system_plan()
    section_id = hashlib.sha1(path.lower().encode("utf-8")).hexdigest()[:12]
    existing = plan.setdefault("sections", {}).get(section_id, {})
    label = Path(path).name or path
    roles = existing.get("roles") or []
    if "Desktop" in label or path.lower().endswith("\\desktop"):
        fit = "Active command-PC workspace. Keep daily-use/front-facing items local; move archives to NAS only after review."
        roles = ["active work", "daily-use local", "archive candidates", "delete review staging"]
        domain = "command_pc"
    elif any(token in path.lower() for token in ("steam", "games", "xboxgames", "steamlibrary")):
        fit = "Performance-local game area. GPU-heavy and launcher-managed files should stay on the command PC."
        roles = ["local performance", "installed games", "launcher-managed"]
        domain = "command_pc"
    elif any(token in path.lower() for token in ("nas", "archive", "backup")):
        fit = "Long-term storage/archive area. This should become the source of truth for stored files."
        roles = ["archive", "backup source", "organized library"]
        domain = "nas"
    else:
        fit = existing.get("fit", "General review section. Decide whether it is active local work, archive/NAS material, or keep-together project data.")
        roles = roles or ["review section", "keep hierarchy", "standalone file sorting"]
        domain = existing.get("domain", "command_pc")
    plan["sections"][section_id] = {
        **existing,
        "path": path,
        "label": label,
        "domain": domain,
        "state": state,
        "updated_at": now_stamp(),
        "counts": {
            "files": summary.get("total_files", 0),
            "folders": summary.get("total_folders", 0),
            "items_scanned": summary.get("items_scanned", 0),
            "size": summary.get("total_size", 0),
        },
        "fit": fit,
        "roles": roles,
        "recommendation": recommendation,
        "evidence": evidence or existing.get("evidence", ""),
    }
    plan["updated_at"] = now_stamp()
    SYSTEM_PLAN_JSON_PATH.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    write_system_plan_markdown(plan)


def is_protected_path(path: Path) -> bool:
    try:
        resolved = str(path.resolve()).lower()
    except OSError:
        resolved = str(path).lower()
    return any(resolved.startswith(prefix) for prefix in PROTECTED_HINTS)


def context_guess(path_value: str) -> tuple[str, list[str], bool]:
    haystack = path_value.lower()
    best_name = ""
    best_score = 0
    best_matches: list[str] = []
    backup_required = False
    for context in CONTEXTS:
        score = 0
        matches = []
        for alias in context["aliases"]:
            if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", haystack):
                score += max(1, len(alias) // 4)
                matches.append(alias)
        if context["id"] == "cpr-business" and score < 2:
            score = 0
            matches = []
        if score > best_score:
            best_score = score
            best_name = context["name"]
            best_matches = matches
            backup_required = bool(context["backup_required"])
    return best_name, best_matches, backup_required


def bucket_for_file(path: Path, context_name: str) -> str:
    ext = path.suffix.lower()
    if context_name == "CPR Business":
        return "Business Review"
    if context_name == "Software / Games" and ext in INSTALLER_EXTS | ARCHIVE_EXTS:
        return "Software Installers And Archives"
    if ext in DOC_EXTS:
        return "Documents"
    if ext in MEDIA_EXTS:
        return "Media"
    if ext in ARCHIVE_EXTS:
        return "Archives"
    if ext in INSTALLER_EXTS:
        return "Software Installers"
    return "Other Loose Files"


def classify_file(path: Path, depth: int) -> tuple[str, str, str, str, list[str]]:
    ext = path.suffix.lower()
    path_lower = str(path).lower()
    signals = [f"extension {ext or '[none]'}"]
    if any(marker in path_lower for marker in LOCAL_PERFORMANCE_MARKERS):
        signals.append("installed game/performance path")
        return "keep-local", "high", "Keep local", "Installed/performance-sensitive game files should not be reorganized.", signals
    if depth <= 1 and ext in DOC_EXTS | MEDIA_EXTS | ARCHIVE_EXTS | INSTALLER_EXTS:
        return "standalone-sort", "low", "Review as loose file", "Top-level file looks like a standalone inbox/Desktop item.", signals
    return "context-bound", "medium", "Keep with folder", "Nested files inherit meaning from their parent folder.", signals


def classify_folder(path: Path, file_count: int, folder_count: int, extensions: dict[str, int], child_names: set[str]) -> tuple[str, str, str, str, list[str]]:
    lower_names = {name.lower() for name in child_names}
    path_lower = str(path).lower()
    signals: list[str] = []
    if any(marker in path_lower for marker in LOCAL_PERFORMANCE_MARKERS) or {"steam_api64.dll", "unityplayer.dll"} & lower_names:
        signals.append("installed game/performance path")
        return "keep-local", "high", "Keep local and intact", "Installed game folders usually depend on launcher-managed paths.", signals
    if PROJECT_MARKERS & lower_names:
        signals.append("project/code markers")
        return "keep-together", "medium", "Keep folder together", "Project folders should be moved only as whole units after review.", signals
    if any(ext in extensions for ext in MEDIA_EXTS) and folder_count > 0:
        signals.append("media/library content")
        return "keep-together", "high", "Keep media hierarchy intact", "Media libraries often depend on folder names and nested structure.", signals
    if file_count > 20 and folder_count == 0:
        signals.append("loose-file cluster")
        return "review-loose-files", "low", "Review folder as loose-file inbox", "Many files with no subfolders suggests a Downloads/Desktop style holding area.", signals
    if folder_count > 0 and file_count / max(folder_count, 1) < 8:
        signals.append("structured folder")
        return "keep-together", "medium", "Review as folder group", "Nested folders suggest hierarchy has meaning.", signals
    if file_count == 0 and folder_count == 0:
        signals.append("empty folder")
        return "review-empty", "low", "Review empty folder", "Empty folders are noted only; this app does not delete.", signals
    return "review", "medium", "Review manually", "Not enough evidence for an automatic recommendation.", signals


def scan_root(root: Path, max_items: int = MAX_ITEMS, max_depth: int = MAX_DEPTH) -> tuple[list[ScanItem], dict]:
    root = root.expanduser()
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(root)
    if is_protected_path(root):
        raise PermissionError("This looks like a protected/system folder. Pick a user folder, drive root, Desktop, Downloads, or project folder.")

    items: list[ScanItem] = []
    total_files = 0
    total_folders = 0
    total_size = 0

    def walk(folder: Path, depth: int) -> tuple[int, int, int, dict[str, int]]:
        nonlocal total_files, total_folders, total_size
        if len(items) >= max_items:
            return 0, 0, 0, {}
        try:
            children = list(folder.iterdir())
        except (OSError, PermissionError):
            return 0, 0, 0, {}
        file_count = 0
        folder_count = 0
        size_bytes = 0
        extensions: dict[str, int] = {}
        child_names = set()
        for child in children:
            if child.name in {"System Volume Information", "$RECYCLE.BIN", "Recovery"}:
                continue
            child_names.add(child.name)
            try:
                if child.is_dir():
                    folder_count += 1
                    total_folders += 1
                    if depth < max_depth:
                        sub_files, sub_folders, sub_size, sub_ext = walk(child, depth + 1)
                        size_bytes += sub_size
                        for ext, count in sub_ext.items():
                            extensions[ext] = extensions.get(ext, 0) + count
                elif child.is_file():
                    file_count += 1
                    total_files += 1
                    stat = child.stat()
                    size_bytes += stat.st_size
                    total_size += stat.st_size
                    ext = child.suffix.lower() or "[none]"
                    extensions[ext] = extensions.get(ext, 0) + 1
                    if depth <= 1 and len(items) < max_items:
                        classification, risk, rec, rationale, signals = classify_file(child, depth)
                        context_name, matches, backup = context_guess(str(child))
                        if context_name:
                            signals.extend([f"context: {context_name}", *[f"match: {m}" for m in matches]])
                        if backup:
                            risk = "medium"
                            rationale += " Business context requires backup confirmation before movement."
                        items.append(
                            ScanItem(
                                id=str(uuid.uuid4()),
                                path=str(child),
                                parent=str(folder),
                                name=child.name,
                                item_type="file",
                                depth=depth + 1,
                                size_bytes=stat.st_size,
                                file_count=1,
                                folder_count=0,
                                extensions={ext: 1},
                                classification=classification,
                                context=context_name,
                                risk=risk,
                                recommendation=rec,
                                rationale=rationale,
                                signals=signals,
                            )
                        )
            except OSError:
                continue
        classification, risk, rec, rationale, signals = classify_folder(folder, file_count, folder_count, extensions, child_names)
        context_name, matches, backup = context_guess(str(folder))
        if context_name:
            signals.extend([f"context: {context_name}", *[f"match: {m}" for m in matches]])
        if backup:
            risk = "medium" if risk == "low" else risk
        items.append(
            ScanItem(
                id=str(uuid.uuid4()),
                path=str(folder),
                parent=str(folder.parent),
                name=folder.name or str(folder),
                item_type="folder",
                depth=depth,
                size_bytes=size_bytes,
                file_count=file_count,
                folder_count=folder_count,
                extensions=dict(sorted(extensions.items(), key=lambda item: item[1], reverse=True)[:12]),
                classification=classification,
                context=context_name,
                risk=risk,
                recommendation=rec,
                rationale=rationale,
                signals=signals,
            )
        )
        return file_count, folder_count, size_bytes, extensions

    walk(root, 0)
    summary = {
        "root": str(root),
        "scanned_at": now_stamp(),
        "total_files": total_files,
        "total_folders": total_folders,
        "total_size": total_size,
        "items_scanned": len(items),
        "truncated": len(items) >= max_items,
        "max_depth": max_depth,
    }
    return items, summary


class OrganizerApp:
    def __init__(self, root: Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1320x820")
        self.doctrine = ensure_doctrine()
        self.path_var = StringVar()
        self.status_var = StringVar(value="Choose a location. This app gathers evidence and safely executes Codex-approved plans.")
        self.filter_var = StringVar(value="all")
        self.show_only_candidates = BooleanVar(value=False)
        self.items: list[ScanItem] = []
        self.summary: dict = {}
        self.move_rows: list[MoveRow] = []
        self.session_path: Path | None = None
        self.selected_item_id: str | None = None
        self._build_ui()
        self._load_last_session()

    def _build_ui(self) -> None:
        top = ttk.Frame(self.root, padding=10)
        top.pack(side=TOP, fill=X)
        ttk.Label(top, text="Work folder").pack(side=LEFT)
        ttk.Entry(top, textvariable=self.path_var, width=90).pack(side=LEFT, padx=8, fill=X, expand=True)
        ttk.Button(top, text="Browse...", command=self.browse).pack(side=LEFT, padx=2)
        ttk.Button(top, text="Scan", command=self.scan).pack(side=LEFT, padx=2)
        ttk.Button(top, text="Open Folder", command=self.open_folder).pack(side=LEFT, padx=2)

        body = ttk.PanedWindow(self.root, orient="horizontal")
        body.pack(fill=BOTH, expand=True, padx=10, pady=4)

        left = ttk.Frame(body)
        right = ttk.Frame(body, width=420)
        body.add(left, weight=4)
        body.add(right, weight=1)

        controls = ttk.Frame(left)
        controls.pack(fill=X, pady=(0, 6))
        ttk.Label(controls, text="Filter").pack(side=LEFT)
        self.filter_box = ttk.Combobox(
            controls,
            textvariable=self.filter_var,
            state="readonly",
            width=20,
            values=["all", "loose", "protected", "needs-review", "approved", "business", "software-games"],
        )
        self.filter_box.pack(side=LEFT, padx=6)
        self.filter_box.bind("<<ComboboxSelected>>", lambda _event: self.refresh_tree())
        ttk.Checkbutton(controls, text="Candidates only", variable=self.show_only_candidates, command=self.refresh_tree).pack(side=LEFT)
        ttk.Button(controls, text="Refresh", command=self.refresh_tree).pack(side=LEFT, padx=4)
        ttk.Button(controls, text="Open Visual Plan", command=self.open_system_plan).pack(side=RIGHT, padx=4)
        ttk.Button(controls, text="Export For Codex", command=self.export_evidence).pack(side=RIGHT, padx=4)

        columns = ("decision", "type", "class", "context", "risk", "size", "recommendation", "path")
        self.tree = ttk.Treeview(left, columns=columns, show="headings", selectmode="browse")
        headings = {
            "decision": "Decision",
            "type": "Type",
            "class": "Scanner Hint",
            "context": "Context",
            "risk": "Risk",
            "size": "Size",
            "recommendation": "Recommendation",
            "path": "Path",
        }
        widths = {"decision": 100, "type": 70, "class": 130, "context": 130, "risk": 70, "size": 90, "recommendation": 210, "path": 520}
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor="w")
        scroll = ttk.Scrollbar(left, orient=VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side=LEFT, fill=BOTH, expand=True)
        scroll.pack(side=RIGHT, fill=Y)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        detail = ttk.LabelFrame(right, text="Selected Item", padding=10)
        detail.pack(fill=X)
        self.detail_text = ttk.Label(detail, text="Select an item.", wraplength=390, justify=LEFT)
        self.detail_text.pack(fill=X)
        note_frame = ttk.Frame(detail)
        note_frame.pack(fill=X, pady=8)
        ttk.Label(note_frame, text="Note").pack(anchor="w")
        self.note_text = ttk.Entry(note_frame)
        self.note_text.pack(fill=X)
        decision_buttons = ttk.Frame(detail)
        decision_buttons.pack(fill=X, pady=4)
        for label, value in [("Approve", "approve"), ("Defer", "defer"), ("Keep Together", "keep-together"), ("Do Not Touch", "do-not-touch")]:
            ttk.Button(decision_buttons, text=label, command=lambda v=value: self.set_decision(v)).pack(fill=X, pady=2)

        plan_box = ttk.LabelFrame(right, text="Codex Plan Executor", padding=10)
        plan_box.pack(fill=BOTH, expand=True, pady=10)
        ttk.Button(plan_box, text="Import Codex Plan JSON", command=self.import_plan).pack(fill=X, pady=2)
        ttk.Button(plan_box, text="Dry Run", command=lambda: self.execute_plan(dry_run=True)).pack(fill=X, pady=2)
        ttk.Button(plan_box, text="Execute Approved Moves", command=lambda: self.execute_plan(dry_run=False)).pack(fill=X, pady=2)
        ttk.Button(plan_box, text="Stage Selected For Delete Review", command=self.stage_selected_for_delete_review).pack(fill=X, pady=2)
        self.plan_tree = ttk.Treeview(plan_box, columns=("action", "approved", "risk", "dest"), show="headings", height=10)
        for col, text, width in [("action", "Action", 85), ("approved", "Approved", 75), ("risk", "Risk", 60), ("dest", "Destination", 260)]:
            self.plan_tree.heading(col, text=text)
            self.plan_tree.column(col, width=width, anchor="w")
        self.plan_tree.pack(fill=BOTH, expand=True, pady=6)
        ttk.Button(plan_box, text="Open Last Staging Folder", command=self.open_last_staging).pack(fill=X)

        status = ttk.Frame(self.root, padding=(10, 4))
        status.pack(fill=X)
        ttk.Label(status, textvariable=self.status_var).pack(side=LEFT, fill=X, expand=True)

    def browse(self) -> None:
        folder = filedialog.askdirectory(title="Choose a folder or drive root to organize")
        if folder:
            self.path_var.set(folder)
            self.load_session_for_path(folder)

    def scan(self) -> None:
        path = self.path_var.get().strip()
        if not path:
            messagebox.showwarning(APP_TITLE, "Choose a folder first.")
            return
        self.status_var.set("Scanning... this may take a minute for large folders.")
        threading.Thread(target=self._scan_worker, args=(path,), daemon=True).start()

    def _scan_worker(self, path: str) -> None:
        try:
            items, summary = scan_root(Path(path))
            self.root.after(0, lambda: self._scan_done(items, summary))
        except Exception as exc:
            self.root.after(0, lambda: messagebox.showerror(APP_TITLE, str(exc)))
            self.root.after(0, lambda: self.status_var.set("Scan failed."))

    def _scan_done(self, items: list[ScanItem], summary: dict) -> None:
        old_decisions = {item.path: (item.decision, item.note) for item in self.items}
        self.items = items
        for item in self.items:
            if item.path in old_decisions:
                item.decision, item.note = old_decisions[item.path]
        self.summary = summary
        self.move_rows = []
        self.save_session()
        update_system_plan_section(
            summary.get("root", ""),
            summary,
            "scanned",
            "Scanned and ready for Codex-guided review. Preserve hierarchy unless a file is clearly standalone.",
        )
        append_activity("scan", {"root": summary.get("root", ""), "summary": summary})
        self.refresh_tree()
        self.refresh_plan()
        self.status_var.set(
            f"Scanned {summary['total_files']} files, {summary['total_folders']} folders, {format_bytes(summary['total_size'])}."
        )

    def refresh_tree(self) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)
        f = self.filter_var.get()
        for item in self.items:
            if self.show_only_candidates.get() and item.classification not in {"standalone-sort", "review-loose-files", "review", "review-empty"}:
                continue
            if f == "loose" and item.classification not in {"standalone-sort", "review-loose-files"}:
                continue
            if f == "protected" and item.classification not in {"keep-together", "keep-local", "context-bound"}:
                continue
            if f == "needs-review" and item.decision != "unreviewed":
                continue
            if f == "approved" and item.decision != "approve":
                continue
            if f == "business" and item.context != "CPR Business":
                continue
            if f == "software-games" and item.context != "Software / Games":
                continue
            self.tree.insert(
                "",
                END,
                iid=item.id,
                values=(
                    item.decision,
                    item.item_type,
                    item.classification,
                    item.context or "",
                    item.risk,
                    format_bytes(item.size_bytes),
                    item.recommendation,
                    item.path,
                ),
            )

    def on_select(self, _event=None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        self.selected_item_id = selected[0]
        item = self.item_by_id(self.selected_item_id)
        if not item:
            return
        self.note_text.delete(0, END)
        self.note_text.insert(0, item.note)
        signals = ", ".join(item.signals) if item.signals else "none"
        self.detail_text.configure(
            text=(
                f"{item.name}\n\n"
                f"{item.rationale}\n\n"
                f"Files: {item.file_count}   Folders: {item.folder_count}   Size: {format_bytes(item.size_bytes)}\n"
                f"Signals: {signals}\n"
                f"Path: {item.path}"
            )
        )

    def item_by_id(self, item_id: str | None) -> ScanItem | None:
        return next((item for item in self.items if item.id == item_id), None)

    def set_decision(self, decision: str) -> None:
        item = self.item_by_id(self.selected_item_id)
        if not item:
            return
        item.decision = decision
        item.note = self.note_text.get().strip()
        self.save_session()
        self.refresh_tree()
        self.status_var.set(f"Saved decision: {decision} for {item.name}")

    def draft_plan(self) -> None:
        if not self.items:
            messagebox.showwarning(APP_TITLE, "Scan a folder first.")
            return
        root = Path(self.summary.get("root") or self.path_var.get())
        stage = root / f"Organized Staging - {datetime.now().strftime('%Y%m%d-%H%M%S')}"
        rows: list[MoveRow] = []
        blocked = 0
        for item in self.items:
            if item.decision != "approve" or item.item_type != "file" or item.classification != "standalone-sort":
                continue
            source = Path(item.path)
            bucket = bucket_for_file(source, item.context)
            dest = stage / bucket / safe_name(source.name)
            conflict = ""
            if item.context == "CPR Business" and "backup confirmed" not in item.note.lower():
                conflict = "Needs note: backup confirmed"
            if dest.exists():
                conflict = "Destination exists"
            if is_protected_path(source):
                conflict = "Protected path"
            if conflict:
                blocked += 1
            rows.append(MoveRow(action="organize", source=str(source), dest=str(dest), reason=item.rationale, risk=item.risk, approved=not conflict, conflict=conflict))
        self.move_rows = rows
        self.refresh_plan()
        self.save_session()
        append_activity("draft_plan", {"root": str(root), "rows": len(rows), "blocked": blocked})
        self.status_var.set(f"Drafted {len(rows)} approved file moves. {blocked} blocked by policy/conflict.")

    def refresh_plan(self) -> None:
        for row in self.plan_tree.get_children():
            self.plan_tree.delete(row)
        for index, row in enumerate(self.move_rows):
            approved = "yes" if row.approved else f"blocked: {row.conflict}"
            self.plan_tree.insert("", END, iid=str(index), values=(row.action, approved, row.risk, row.dest))

    def session_output_dir(self) -> Path:
        return STATE_DIR / f"{self.session_file().stem}-outputs"

    def open_doctrine(self) -> None:
        self.doctrine = ensure_doctrine()
        os.startfile(DOCTRINE_PATH)
        append_activity("open_doctrine", {"path": str(DOCTRINE_PATH)})

    def open_system_plan(self) -> None:
        plan = load_system_plan()
        write_system_plan_markdown(plan)
        os.startfile(SYSTEM_PLAN_HTML_PATH)
        append_activity("open_system_plan", {"path": str(SYSTEM_PLAN_HTML_PATH)})

    def evidence_packet(self, limit: int = 500) -> dict:
        by_class = Counter(item.classification for item in self.items)
        by_context = Counter(item.context or "Unclassified" for item in self.items)
        by_decision = Counter(item.decision for item in self.items)
        priority = {"keep-together": 0, "review-loose-files": 1, "standalone-sort": 2, "review": 3, "review-empty": 4}
        selected = sorted(self.items, key=lambda item: (priority.get(item.classification, 9), item.depth, -item.size_bytes))[:limit]
        return {
            "exported_at": now_stamp(),
            "app": APP_TITLE,
            "root": self.summary.get("root") or self.path_var.get().strip(),
            "doctrine": self.doctrine,
            "summary": self.summary,
            "counts": {
                "by_classification": dict(by_class),
                "by_context": dict(by_context),
                "by_decision": dict(by_decision),
            },
            "items": [asdict(item) for item in selected],
            "current_plan": [asdict(row) for row in self.move_rows],
        }

    def evidence_markdown(self, packet: dict) -> str:
        lines = [
            "# Cleanup Evidence Packet",
            "",
            f"- Exported: {packet['exported_at']}",
            f"- Root: `{packet.get('root', '')}`",
            f"- Items included: {len(packet.get('items', []))}",
            "",
            "## Counts",
            "",
        ]
        for label, values in packet.get("counts", {}).items():
            lines.append(f"### {label}")
            for key, value in sorted(values.items(), key=lambda pair: (-pair[1], pair[0])):
                lines.append(f"- {key}: {value}")
            lines.append("")
        lines.extend(["## High Signal Items", ""])
        for item in packet.get("items", [])[:120]:
            lines.extend(
                [
                    f"### {item['name']}",
                    f"- Path: `{item['path']}`",
                    f"- Type: {item['item_type']} | Size: {format_bytes(item['size_bytes'])}",
                    f"- Hint: {item['classification']} | Context: {item.get('context') or 'none'} | Risk: {item['risk']}",
                    f"- Recommendation: {item['recommendation']}",
                    f"- Rationale: {item['rationale']}",
                    "",
                ]
            )
        return "\n".join(lines)

    def export_evidence(self) -> None:
        if not self.items:
            messagebox.showwarning(APP_TITLE, "Scan a folder first.")
            return
        out_dir = self.session_output_dir()
        out_dir.mkdir(parents=True, exist_ok=True)
        packet = self.evidence_packet(limit=700)
        json_path = out_dir / "codex-evidence.json"
        md_path = out_dir / "codex-evidence.md"
        json_path.write_text(json.dumps(packet, indent=2), encoding="utf-8")
        md_path.write_text(self.evidence_markdown(packet), encoding="utf-8")
        update_system_plan_section(
            packet.get("root", ""),
            self.summary,
            "evidence-exported",
            "Evidence exported for Codex-guided recommendation and execution planning.",
            str(md_path),
        )
        append_activity("export_evidence", {"json": str(json_path), "markdown": str(md_path), "items": len(packet["items"])})
        self.status_var.set(f"Evidence exported: {json_path}")
        messagebox.showinfo(APP_TITLE, f"Evidence exported:\n{json_path}\n{md_path}")

    def normalize_plan_rows(self, raw_rows: list[dict]) -> list[MoveRow]:
        rows: list[MoveRow] = []
        allowed = {"organize", "stage-delete"}
        for raw in raw_rows:
            action = str(raw.get("action") or "organize").strip().lower()
            if action in {"delete", "remove", "trash"}:
                action = "stage-delete"
            if action not in allowed:
                raise ValueError(f"Unsupported plan action: {action}")
            source = str(raw.get("source") or "").strip()
            if not source:
                raise ValueError("Plan row is missing source.")
            dest = str(raw.get("dest") or raw.get("destination") or "").strip()
            if action == "stage-delete" and not dest:
                dest = str(delete_review_destination(Path(source)))
            if not dest:
                raise ValueError(f"Plan row is missing destination: {source}")
            conflict = str(raw.get("conflict") or "")
            if is_protected_path(Path(source)):
                conflict = "Protected path"
            if Path(dest).exists():
                conflict = "Destination exists"
            rows.append(
                MoveRow(
                    action=action,
                    source=source,
                    dest=dest,
                    reason=str(raw.get("reason") or raw.get("rationale") or "Imported cleanup plan row."),
                    risk=str(raw.get("risk") or "medium"),
                    approved=bool(raw.get("approved", not conflict)),
                    conflict=conflict,
                )
            )
        return rows

    def import_plan(self) -> None:
        path = filedialog.askopenfilename(title="Import cleanup plan JSON", filetypes=[("JSON files", "*.json"), ("All files", "*.*")])
        if not path:
            return
        try:
            payload = json.loads(Path(path).read_text(encoding="utf-8"))
            raw_rows = payload if isinstance(payload, list) else payload.get("plan") or payload.get("rows") or payload.get("actions") or []
            if not isinstance(raw_rows, list):
                raise ValueError("Plan JSON must contain a list, or a plan/rows/actions list.")
            self.move_rows = self.normalize_plan_rows(raw_rows)
            self.refresh_plan()
            self.save_session()
            append_activity("import_plan", {"path": path, "rows": len(self.move_rows)})
            self.status_var.set(f"Imported {len(self.move_rows)} plan rows.")
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Could not import plan:\n{exc}")

    def export_plan(self) -> None:
        if not self.move_rows:
            messagebox.showwarning(APP_TITLE, "There is no current plan to export.")
            return
        out_dir = self.session_output_dir()
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / "current-plan.json"
        payload = {
            "exported_at": now_stamp(),
            "root": self.summary.get("root") or self.path_var.get().strip(),
            "doctrine_path": str(DOCTRINE_PATH),
            "rows": [asdict(row) for row in self.move_rows],
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        append_activity("export_plan", {"path": str(path), "rows": len(self.move_rows)})
        self.status_var.set(f"Plan exported: {path}")
        messagebox.showinfo(APP_TITLE, f"Plan exported:\n{path}")

    def stage_selected_for_delete_review(self) -> None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(APP_TITLE, "Select one scanned item first.")
            return
        item = self.item_by_id(selected[0])
        if not item:
            return
        source = Path(item.path)
        if not source.exists():
            messagebox.showwarning(APP_TITLE, f"Source no longer exists:\n{source}")
            return
        if is_protected_path(source):
            messagebox.showwarning(APP_TITLE, "Protected paths cannot be staged from this app.")
            return
        if item.item_type == "folder":
            ok = messagebox.askyesno(APP_TITLE, f"Stage this whole folder for Delete Review?\n\n{source}\n\nThis moves it, but does not permanently delete it.")
        else:
            ok = messagebox.askyesno(APP_TITLE, f"Stage this file for Delete Review?\n\n{source}\n\nThis moves it, but does not permanently delete it.")
        if not ok:
            return
        dest = delete_review_destination(source)
        row = MoveRow(
            action="stage-delete",
            source=str(source),
            dest=str(dest),
            reason=f"Manual Delete Review staging from {APP_TITLE}: {item.rationale}",
            risk=item.risk,
            approved=True,
            conflict="Destination exists" if dest.exists() else "",
        )
        if row.conflict:
            messagebox.showwarning(APP_TITLE, row.conflict)
            return
        self.write_manifest([row], dry_run=False)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(dest))
        self.move_rows.append(row)
        self.items = [existing for existing in self.items if existing.id != item.id]
        self.refresh_tree()
        self.refresh_plan()
        self.save_session()
        append_activity("stage_delete_review", {"source": str(source), "dest": str(dest)})
        self.status_var.set(f"Staged for Delete Review: {dest}")

    def execute_plan(self, dry_run: bool) -> None:
        approved = [row for row in self.move_rows if row.approved and not row.conflict]
        if not approved:
            messagebox.showwarning(APP_TITLE, "No approved move rows. Draft a plan after marking files approve.")
            return
        if not dry_run:
            ok = messagebox.askyesno(
                APP_TITLE,
                "Execute approved plan rows now?\n\nThis does not permanently delete anything. Delete candidates go to Desktop\\Delete Review. A manifest and undo script will be written.",
            )
            if not ok:
                return
        manifest = self.write_manifest(approved, dry_run)
        moved = 0
        skipped = 0
        if not dry_run:
            for row in approved:
                source = Path(row.source)
                dest = Path(row.dest)
                if not source.exists() or dest.exists():
                    skipped += 1
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(source), str(dest))
                moved += 1
        else:
            moved = len(approved)
        self.status_var.set(f"{'Dry run' if dry_run else 'Executed'}: {moved} staged, {skipped} skipped. Manifest: {manifest}")
        update_system_plan_section(
            self.summary.get("root") or self.path_var.get(),
            self.summary,
            "dry-run" if dry_run else "executed",
            f"{'Dry run completed' if dry_run else 'Approved moves executed'}: {moved} staged, {skipped} skipped.",
            str(manifest),
        )
        append_activity("execute_plan", {"dry_run": dry_run, "moved": moved, "skipped": skipped, "manifest": str(manifest)})
        messagebox.showinfo(APP_TITLE, self.status_var.get())

    def write_manifest(self, rows: list[MoveRow], dry_run: bool) -> Path:
        stage = self.session_output_dir()
        stage.mkdir(parents=True, exist_ok=True)
        label = "dry-run" if dry_run else "executed"
        manifest = stage / f"manifest-{label}.jsonl"
        with manifest.open("w", encoding="utf-8") as handle:
            for row in rows:
                record = asdict(row)
                record["ts"] = now_stamp()
                record["restore_command"] = f"Move-Item -LiteralPath {json.dumps(row.dest)} -Destination {json.dumps(row.source)}"
                handle.write(json.dumps(record) + "\n")
        if not dry_run:
            undo = stage / "undo.ps1"
            lines = ["$ErrorActionPreference = 'Stop'", "# Review before running. This reverses Cleanup Command Center moves."]
            for row in reversed(rows):
                lines.append(f"Move-Item -LiteralPath {json.dumps(row.dest)} -Destination {json.dumps(row.source)}")
            undo.write_text("\n".join(lines) + "\n", encoding="utf-8")
        summary = stage / "summary.md"
        summary.write_text(self.plan_summary_markdown(rows, dry_run), encoding="utf-8")
        return manifest

    def plan_summary_markdown(self, rows: list[MoveRow], dry_run: bool) -> str:
        lines = [
            f"# Cleanup Command Center {'Dry Run' if dry_run else 'Execution'}",
            "",
            f"- Time: {now_stamp()}",
            f"- Work root: {self.summary.get('root') or self.path_var.get()}",
            f"- Rows: {len(rows)}",
            "",
            "## Actions",
            "",
        ]
        for row in rows:
            lines.extend(
                [
                    f"### {row.action}: {Path(row.source).name}",
                    f"- Source: `{row.source}`",
                    f"- Destination: `{row.dest}`",
                    f"- Risk: `{row.risk}`",
                    f"- Reason: {row.reason}",
                    "",
                ]
            )
        return "\n".join(lines)

    def ask_gemini(self) -> None:
        if not self.items:
            messagebox.showwarning(APP_TITLE, "Scan a folder first.")
            return
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            messagebox.showwarning(APP_TITLE, "GEMINI_API_KEY is not visible to this app. Start it from an environment that has the key.")
            return
        self.status_var.set("Asking Gemini for review hints...")
        threading.Thread(target=self._gemini_worker, args=(api_key,), daemon=True).start()

    def _gemini_worker(self, api_key: str) -> None:
        try:
            packet = self.compact_review_packet(limit=15)
            prompt = {
                "role": "You are a cautious local file organization reviewer. You only assign review states.",
                "rules": [
                    "Preserve folder hierarchy unless a top-level file is clearly loose.",
                    "Business/CPR files should be defer unless backup is confirmed.",
                    "Installed games and launcher libraries stay local.",
                    "Do not recommend deletion.",
                    "Do not propose destinations.",
                    "Do not recommend moving whole folders. Use keep-together or defer for folders.",
                    "For files, use approve only when the item is clearly a loose standalone file.",
                    "Return one valid JSON object only.",
                ],
                "schema": {
                    "suggestions": [
                        {
                            "path": "path from packet",
                            "state": "approve | defer | keep-together | do-not-touch",
                            "confidence": "low | medium | high",
                            "reason": "short reason",
                            "note": "short optional note for the human review field",
                        }
                    ]
                },
                "packet": packet,
            }
            body = json.dumps(
                {
                    "contents": [{"parts": [{"text": json.dumps(prompt, separators=(",", ":"))}]}],
                    "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 4096},
                },
                ensure_ascii=True,
            )
            model = os.environ.get("GEMINI_MODEL", "gemini-flash-latest")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{quote(model, safe='')}:generateContent?key={quote(api_key, safe='')}"
            result = subprocess.run(
                ["curl.exe", "--silent", "--show-error", "--max-time", "45", "-H", "Content-Type: application/json", "-d", "@-", url],
                input=body,
                capture_output=True,
                text=True,
                timeout=50,
            )
            if result.returncode != 0:
                raise RuntimeError(result.stderr.strip() or f"curl exited {result.returncode}")
            data = json.loads(result.stdout or "{}")
            if "error" in data:
                raise RuntimeError(data["error"].get("message", "Gemini returned an error"))
            text = ""
            finish_reasons = []
            for candidate in data.get("candidates", []):
                finish_reasons.append(candidate.get("finishReason", ""))
                for part in candidate.get("content", {}).get("parts", []):
                    text += part.get("text", "")
            if any(reason and reason != "STOP" for reason in finish_reasons):
                raise RuntimeError(f"Gemini response did not finish cleanly: {', '.join(finish_reasons)}")
            parsed = json.loads(text)
            self.validate_gemini_hints(parsed, packet)
            text = json.dumps(parsed, indent=2)
            self.root.after(0, lambda: self.show_ai_hints(text))
        except Exception as exc:
            self.root.after(0, lambda: messagebox.showerror(APP_TITLE, str(exc)))
            self.root.after(0, lambda: self.status_var.set("Gemini review failed."))

    def compact_review_packet(self, limit: int = 15) -> dict:
        priority = {"keep-together": 0, "review-loose-files": 1, "standalone-sort": 2, "review": 3, "review-empty": 4}
        selected = sorted(self.items, key=lambda item: (priority.get(item.classification, 9), item.depth, -item.size_bytes))[:limit]
        root_path = self.summary.get("root") or self.path_var.get().strip()
        return {
            "summary": {
                "root": root_path,
                "total_files": self.summary.get("total_files", 0),
                "total_folders": self.summary.get("total_folders", 0),
                "items_scanned": self.summary.get("items_scanned", len(self.items)),
                "truncated": self.summary.get("truncated", False),
            },
            "items": [
                {
                    "path": item.path.replace(root_path, "%ROOT%") if root_path else item.path,
                    "type": item.item_type,
                    "depth": item.depth,
                    "hint": item.classification,
                    "context": item.context,
                    "risk": item.risk,
                    "counts": [item.file_count, item.folder_count],
                    "top_extensions": item.extensions,
                    "signals": item.signals[:6],
                }
                for item in selected
            ],
        }

    def validate_gemini_hints(self, payload: dict, packet: dict) -> None:
        if not isinstance(payload, dict) or not isinstance(payload.get("suggestions"), list):
            raise ValueError("Gemini did not return a suggestions array.")
        allowed_states = {"approve", "defer", "keep-together", "do-not-touch"}
        allowed_paths = {item["path"] for item in packet.get("items", [])}
        for suggestion in payload["suggestions"]:
            if suggestion.get("path") not in allowed_paths:
                raise ValueError(f"Gemini suggested an unknown path: {suggestion.get('path')}")
            if suggestion.get("state") not in allowed_states:
                raise ValueError(f"Gemini suggested an invalid state: {suggestion.get('state')}")
            for blocked_key in ("action", "destination", "delete"):
                if blocked_key in suggestion:
                    raise ValueError(f"Gemini returned blocked key '{blocked_key}'.")

    def show_ai_hints(self, text: str) -> None:
        path = self.session_file().with_suffix(".gemini.txt")
        path.write_text(f"[{now_stamp()}]\n{text}", encoding="utf-8")
        self.status_var.set(f"Gemini hints saved: {path}")
        viewer = Toplevel(self.root)
        viewer.title("Gemini Review Hints")
        viewer.geometry("900x650")
        box = ttk.Frame(viewer, padding=10)
        box.pack(fill=BOTH, expand=True)
        text_widget = Text(box, wrap="word")
        text_widget.pack(fill=BOTH, expand=True)
        text_widget.insert("1.0", text)
        text_widget.configure(state="disabled")

    def review_packet(self, limit: int = 100) -> dict:
        priority = {"keep-together": 0, "review-loose-files": 1, "standalone-sort": 2, "review": 3}
        selected = sorted(self.items, key=lambda item: (priority.get(item.classification, 9), item.depth, -item.size_bytes))[:limit]
        return {
            "summary": self.summary,
            "contexts": CONTEXTS,
            "items": [
                {
                    "path": item.path,
                    "type": item.item_type,
                    "scanner_hint": item.classification,
                    "context": item.context,
                    "risk": item.risk,
                    "recommendation": item.recommendation,
                    "rationale": item.rationale,
                    "decision": item.decision,
                    "note": item.note,
                    "signals": item.signals,
                }
                for item in selected
            ],
        }

    def export_review_packet(self) -> None:
        if not self.items:
            messagebox.showwarning(APP_TITLE, "Scan a folder first.")
            return
        path = self.session_file().with_suffix(".review-packet.json")
        path.write_text(json.dumps(self.review_packet(limit=200), indent=2), encoding="utf-8")
        self.status_var.set(f"Review packet exported: {path}")
        messagebox.showinfo(APP_TITLE, f"Review packet exported:\n{path}")

    def session_file(self) -> Path:
        path = self.path_var.get().strip() or self.summary.get("root", "unsaved")
        return STATE_DIR / slug_for_path(path)

    def save_session(self) -> None:
        if not self.path_var.get().strip() and not self.summary:
            return
        data = {
            "saved_at": now_stamp(),
            "path": self.path_var.get().strip(),
            "summary": self.summary,
            "items": [asdict(item) for item in self.items],
            "move_rows": [asdict(row) for row in self.move_rows],
        }
        path = self.session_file()
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        (STATE_DIR / "_last_session.txt").write_text(str(path), encoding="utf-8")
        self.session_path = path

    def load_session_for_path(self, folder: str) -> None:
        path = STATE_DIR / slug_for_path(folder)
        if path.exists():
            self.load_session(path)

    def _load_last_session(self) -> None:
        pointer = STATE_DIR / "_last_session.txt"
        if pointer.exists():
            path = Path(pointer.read_text(encoding="utf-8").strip())
            if path.exists():
                self.load_session(path)

    def load_session(self, path: Path) -> None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.path_var.set(data.get("path", ""))
            self.summary = data.get("summary", {})
            self.items = [ScanItem(**item) for item in data.get("items", [])]
            rows = []
            for row in data.get("move_rows", []):
                if "action" not in row:
                    row["action"] = "organize"
                rows.append(MoveRow(**row))
            self.move_rows = rows
            self.session_path = path
            self.refresh_tree()
            self.refresh_plan()
            self.status_var.set(f"Loaded session from {path.name}")
        except Exception as exc:
            self.status_var.set(f"Could not load previous session: {exc}")

    def open_folder(self) -> None:
        path = self.path_var.get().strip()
        if path and Path(path).exists():
            os.startfile(path)

    def open_last_staging(self) -> None:
        if self.move_rows:
            stage = Path(self.move_rows[0].dest).parents[1]
            if stage.exists():
                os.startfile(stage)
                return
        messagebox.showinfo(APP_TITLE, "No staging folder exists yet.")


def main() -> int:
    root = Tk()
    style = ttk.Style(root)
    if "vista" in style.theme_names():
        style.theme_use("vista")
    app = OrganizerApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
