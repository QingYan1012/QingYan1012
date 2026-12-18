#!/usr/bin/env python3
"""Zero-dependency GitHub Profile SVG generator for QingYan1012.

Generates cohesive cyber-tech dark-gradient SVG assets:
- assets/hero-banner.svg
- assets/stats-dashboard.svg
- assets/tech-stack.svg
- assets/projects/<repo>.svg (6 featured project bento cards)

In GitHub Actions (when GITHUB_TOKEN is available), fetches live stats via
GitHub GraphQL + REST APIs. Supports --offline for deterministic local builds.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

USERNAME = "QingYan1012"
TZ_CN = dt.timezone(dt.timedelta(hours=8))

LANG_COLORS: dict[str, str] = {
    "Python": "#38BDF8",
    "TypeScript": "#60A5FA",
    "Rust": "#F97316",
    "JavaScript": "#FACC15",
    "Dart": "#2DD4BF",
    "Shell": "#34D399",
    "HTML": "#FB7185",
    "CSS": "#A78BFA",
    "GLSL": "#818CF8",
}


@dataclasses.dataclass(frozen=True)
class FeaturedProject:
    slug: str
    title: str
    subtitle: str
    description: str
    language: str
    tags: tuple[str, ...]
    badge: str
    accent: str


FEATURED_PROJECTS: tuple[FeaturedProject, ...] = (
    FeaturedProject(
        slug="nexustv",
        title="NexusTV",
        subtitle="Cross-Platform IPTV & Live Player",
        description="Tauri v2 + Rust 组播网关 + React 19，覆盖全端桌面/移动/TV",
        language="TypeScript",
        tags=("Tauri v2", "Rust", "React 19", "HLS.js"),
        badge="v0.6.0 · Cross-OS",
        accent="#38BDF8",
    ),
    FeaturedProject(
        slug="ovital-map-sources",
        title="Ovital Map Sources",
        subtitle="GIS Tile Source Pipeline & QR Hub",
        description="全网图源采集、语义去重、瓦片测活与原生 ovobj 二维码分发",
        language="Python",
        tags=("GIS", "XYZ/WMTS", "QGIS", "Actions"),
        badge="226+ Live Tiles",
        accent="#34D399",
    ),
    FeaturedProject(
        slug="streamtv-sources",
        title="StreamTV Sources",
        subtitle="7×24h 2-Hop Live & EPG Aggregator",
        description="每 6 小时 2-Hop 真实分片测活，聚合 27K+ 线路与 110K+ EPG",
        language="Python",
        tags=("IPTV", "XMLTV EPG", "2-Hop", "CDN"),
        badge="Auto-Sync · 6h",
        accent="#818CF8",
    ),
    FeaturedProject(
        slug="media-downloader-web",
        title="Media Downloader Web",
        subtitle="Local-First Multimedia & AI Suite",
        description="FastAPI + Vue 3 聚合媒体下载、无损音乐检索与 AI 字幕处理",
        language="Python",
        tags=("FastAPI", "Vue 3", "FFmpeg", "GPL-3.0"),
        badge="Local-First AI",
        accent="#F472B6",
    ),
    FeaturedProject(
        slug="tiny-stack-vm-01",
        title="Tiny Stack VM",
        subtitle="6.5 KB Exact-Semantics Virtual Machine",
        description="40/40 练习用例全过、4,000/4,000 Fuzz 与参考实现零误差对齐",
        language="TypeScript",
        tags=("VM", "Compiler", "6.5 KB", "Fuzz 4K"),
        badge="4K/4K Fuzz Pass",
        accent="#60A5FA",
    ),
    FeaturedProject(
        slug="tiny-chess-engine",
        title="Tiny Chess Engine",
        subtitle="4 KB Pure Python Chess Engine",
        description="极限体积约束下的纯 Python 国际象棋搜索与局面评估引擎",
        language="Python",
        tags=("Search", "Alpha-Beta", "4 KB", "Agent"),
        badge="4 KB Engine",
        accent="#FBBF24",
    ),
)


@dataclasses.dataclass
class ProfileStats:
    username: str
    public_repos: int
    total_stars: int
    followers: int
    following: int
    commits_ytd: int
    pull_requests: int
    languages: list[tuple[str, float]]
    repo_stars: dict[str, int]
    updated_at: str


def default_stats() -> ProfileStats:
    """Return baseline snapshot stats used in offline mode or API fallback."""
    now_cn = dt.datetime.now(TZ_CN).strftime("%Y-%m-%d %H:%M UTC+8")
    return ProfileStats(
        username=USERNAME,
        public_repos=51,
        total_stars=3,
        followers=3,
        following=30,
        commits_ytd=120,
        pull_requests=6,
        languages=[
            ("Python", 48.0),
            ("TypeScript", 26.0),
            ("JavaScript", 14.0),
            ("Rust", 6.0),
            ("Dart", 4.0),
            ("Shell", 2.0),
        ],
        repo_stars={
            "ovital-map-sources": 1,
            "nexustv": 0,
            "streamtv-sources": 0,
            "media-downloader-web": 0,
            "tiny-stack-vm-01": 0,
            "tiny-chess-engine": 0,
        },
        updated_at=now_cn,
    )


def _github_request(url: str, token: str, payload: dict[str, Any] | None = None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-generator",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def aggregate_stats_from_graphql(username: str, gql_data: dict[str, Any], updated_at: str | None = None) -> ProfileStats:
    """Parse GitHub GraphQL user payload into ProfileStats."""
    user = gql_data["data"]["user"]
    repos = user["repositories"]["nodes"]
    total_stars = sum(int(r.get("stargazerCount", 0)) for r in repos)
    repo_stars = {r["name"]: int(r.get("stargazerCount", 0)) for r in repos}

    lang_totals: dict[str, int] = {}
    for repo in repos:
        if repo.get("isFork"):
            continue
        for edge in repo.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            size = int(edge.get("size", 0))
            if size > 0:
                lang_totals[name] = lang_totals.get(name, 0) + size

    total_bytes = sum(lang_totals.values())
    if total_bytes > 0:
        sorted_langs = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)[:6]
        languages = [(name, round(size * 100.0 / total_bytes, 1)) for name, size in sorted_langs]
    else:
        languages = default_stats().languages

    contrib = user.get("contributionsCollection", {})
    commits_ytd = int(contrib.get("totalCommitContributions", 0)) + int(
        contrib.get("restrictedContributionsCount", 0)
    )
    prs = int(user.get("pullRequests", {}).get("totalCount", 0))

    return ProfileStats(
        username=username,
        public_repos=int(user["repositories"].get("totalCount", len(repos))),
        total_stars=total_stars,
        followers=int(user["followers"].get("totalCount", 0)),
        following=int(user["following"].get("totalCount", 0)),
        commits_ytd=commits_ytd,
        pull_requests=prs,
        languages=languages,
        repo_stars=repo_stars,
        updated_at=updated_at or dt.datetime.now(TZ_CN).strftime("%Y-%m-%d %H:%M UTC+8"),
    )


def fetch_live_stats(username: str, token: str) -> ProfileStats:
    """Fetch live GitHub metrics using GraphQL when token is set."""
    query = """
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        following { totalCount }
        pullRequests { totalCount }
        contributionsCollection {
          totalCommitContributions
          restrictedContributionsCount
        }
        repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER) {
          totalCount
          nodes {
            name
            isFork
            stargazerCount
            languages(first: 6, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name }
              }
            }
          }
        }
      }
    }
    """
    payload = _github_request(
        "https://api.github.com/graphql",
        token,
        {"query": query, "variables": {"login": username}},
    )
    if "errors" in payload:
        raise RuntimeError(f"GraphQL error: {payload['errors']}")
    return aggregate_stats_from_graphql(username, payload)


def esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def render_hero_banner(stats: ProfileStats) -> str:
    chips = [
        ("Tauri v2 · Rust", "#38BDF8", 156),
        ("Python · AI Agents", "#818CF8", 174),
        ("GIS · Tile Pipelines", "#34D399", 170),
        ("React 19 · TypeScript", "#60A5FA", 190),
    ]
    chip_svg = []
    cx = 54
    for label, color, w in chips:
        chip_svg.append(
            f'<g transform="translate({cx}, 214)">'
            f'<rect width="{w}" height="32" rx="16" fill="#0F172A" fill-opacity="0.88" '
            f'stroke="{color}" stroke-opacity="0.55" stroke-width="1.2"/>'
            f'<circle cx="16" cy="16" r="4" fill="{color}"/>'
            f'<text x="28" y="21" fill="#E2E8F0" font-size="12.5" font-weight="600" '
            f'font-family="\'Segoe UI\', \'Inter\', system-ui, sans-serif">{esc(label)}</text>'
            f"</g>"
        )
        cx += w + 12

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="290" viewBox="0 0 1200 290" role="img" aria-label="QingYan1012 Hero Banner">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#060B16"/>
      <stop offset="52%" stop-color="#0B1528"/>
      <stop offset="100%" stop-color="#111C38"/>
    </linearGradient>
    <radialGradient id="glowLeft" cx="18%" cy="28%" r="48%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowRight" cx="85%" cy="72%" r="46%">
      <stop offset="0%" stop-color="#6366F1" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#6366F1" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#F8FAFC"/>
      <stop offset="55%" stop-color="#7DD3FC"/>
      <stop offset="100%" stop-color="#A5B4FC"/>
    </linearGradient>
    <pattern id="cyberGrid" width="36" height="36" patternUnits="userSpaceOnUse">
      <path d="M 36 0 L 0 0 0 36" fill="none" stroke="#38BDF8" stroke-opacity="0.07" stroke-width="1"/>
    </pattern>
  </defs>

  <rect width="1200" height="290" rx="18" fill="url(#bgGrad)"/>
  <rect width="1200" height="290" rx="18" fill="url(#cyberGrid)"/>
  <rect width="1200" height="290" rx="18" fill="url(#glowLeft)"/>
  <rect width="1200" height="290" rx="18" fill="url(#glowRight)"/>
  <rect x="1" y="1" width="1198" height="288" rx="17" fill="none" stroke="#38BDF8" stroke-opacity="0.26" stroke-width="1.5"/>

  <!-- Top Terminal Bar -->
  <circle cx="56" cy="44" r="5" fill="#F43F5E" fill-opacity="0.85"/>
  <circle cx="74" cy="44" r="5" fill="#F59E0B" fill-opacity="0.85"/>
  <circle cx="92" cy="44" r="5" fill="#10B981" fill-opacity="0.85"/>
  <text x="114" y="48" fill="#7DD3FC" font-size="13" font-family="\'Cascadia Code\', \'JetBrains Mono\', Consolas, monospace">
    ~/qingyan1012 $ whoami --role=builder
  </text>

  <!-- Status Pill -->
  <g transform="translate(938, 28)">
    <rect width="212" height="30" rx="15" fill="#0F172A" fill-opacity="0.85" stroke="#34D399" stroke-opacity="0.45" stroke-width="1"/>
    <circle cx="18" cy="15" r="4.5" fill="#34D399">
      <animate attributeName="opacity" values="1;0.35;1" dur="2.4s" repeatCount="indefinite"/>
    </circle>
    <text x="32" y="19.5" fill="#A7F3D0" font-size="12" font-weight="600" font-family="\'Cascadia Code\', Consolas, monospace">
      BUILDING · {stats.public_repos} PUBLIC REPOS
    </text>
  </g>

  <!-- Main Heading -->
  <text x="54" y="120" fill="url(#titleGrad)" font-size="48" font-weight="800" letter-spacing="-0.5"
        font-family="\'Segoe UI\', \'Inter\', system-ui, sans-serif">
    QingYan1012
  </text>
  <text x="54" y="160" fill="#CBD5E1" font-size="19" font-weight="500"
        font-family="\'Segoe UI\', \'PingFang SC\', \'Microsoft YaHei\', sans-serif">
    Full-Stack Builder · AI Agent Engineering · GIS &amp; Cross-Platform Media Systems
  </text>
  <text x="54" y="190" fill="#94A3B8" font-size="14.5"
        font-family="\'Segoe UI\', \'PingFang SC\', \'Microsoft YaHei\', sans-serif">
    专注跨平台应用（Tauri / Rust）、全自动数据测活管线（IPTV / GIS 图源）与极限约束下的 Agent 工程实践
  </text>

  {"".join(chip_svg)}

  <!-- Right Side Decorative HUD -->
  <g transform="translate(860, 88)">
    <rect width="290" height="162" rx="14" fill="#091120" fill-opacity="0.86" stroke="#38BDF8" stroke-opacity="0.25" stroke-width="1.2"/>
    <text x="20" y="30" fill="#38BDF8" font-size="12" font-weight="700" font-family="\'Cascadia Code\', Consolas, monospace">
      SYSTEM // FOCUS AREAS
    </text>
    <line x1="20" y1="42" x2="270" y2="42" stroke="#1E293B" stroke-width="1"/>
    <text x="20" y="68" fill="#E2E8F0" font-size="13" font-family="\'Cascadia Code\', Consolas, monospace">
      01  Cross-Platform Apps
    </text>
    <text x="20" y="94" fill="#E2E8F0" font-size="13" font-family="\'Cascadia Code\', Consolas, monospace">
      02  AI Agent &amp; Tooling
    </text>
    <text x="20" y="120" fill="#E2E8F0" font-size="13" font-family="\'Cascadia Code\', Consolas, monospace">
      03  GIS &amp; Live Pipelines
    </text>
    <text x="20" y="146" fill="#7DD3FC" font-size="12" font-family="\'Cascadia Code\', Consolas, monospace">
      status: shipping_in_prod ✓
    </text>
  </g>
</svg>
'''


def render_stats_dashboard(stats: ProfileStats) -> str:
    metrics = [
        ("PUBLIC REPOS", str(stats.public_repos), "#38BDF8", "Original & Forks"),
        ("COMMITS (YTD)", str(stats.commits_ytd), "#34D399", "Active Iteration"),
        ("TOTAL STARS", str(stats.total_stars), "#FBBF24", "Community Signal"),
        ("FOLLOWERS", str(stats.followers), "#A78BFA", f"Following {stats.following}"),
    ]

    metric_cards = []
    for idx, (label, val, color, sub) in enumerate(metrics):
        x = 24 + idx * 182
        metric_cards.append(
            f'<g transform="translate({x}, 54)">'
            f'<rect width="166" height="122" rx="12" fill="#0B1324" stroke="{color}" stroke-opacity="0.32" stroke-width="1.2"/>'
            f'<rect width="166" height="4" rx="2" fill="{color}" fill-opacity="0.85"/>'
            f'<text x="16" y="30" fill="#94A3B8" font-size="11" font-weight="700" font-family="\'Cascadia Code\', Consolas, monospace">{esc(label)}</text>'
            f'<text x="16" y="76" fill="#F8FAFC" font-size="34" font-weight="800" font-family="\'Segoe UI\', system-ui, sans-serif">{esc(val)}</text>'
            f'<text x="16" y="104" fill="{color}" font-size="11.5" font-weight="600" font-family="\'Segoe UI\', system-ui, sans-serif">{esc(sub)}</text>'
            f"</g>"
        )

    # Language bar segments inside right panel (width 390)
    bar_x = 0
    bar_width = 390.0
    total_pct = sum(pct for _, pct in stats.languages) or 100.0
    segments = []
    legend = []
    for i, (lang, pct) in enumerate(stats.languages[:6]):
        color = LANG_COLORS.get(lang, "#94A3B8")
        seg_w = max(4.0, bar_width * (pct / total_pct))
        if i == len(stats.languages[:6]) - 1:
            seg_w = max(4.0, bar_width - bar_x)
        segments.append(f'<rect x="{bar_x:.1f}" y="0" width="{seg_w:.1f}" height="10" fill="{color}"/>')
        bar_x += seg_w

        col = i % 2
        row = i // 2
        lx = col * 195
        ly = 34 + row * 24
        legend.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<circle cx="5" cy="5" r="4.5" fill="{color}"/>'
            f'<text x="16" y="9" fill="#E2E8F0" font-size="12.5" font-weight="600" font-family="\'Segoe UI\', system-ui, sans-serif">{esc(lang)}</text>'
            f'<text x="172" y="9" text-anchor="end" fill="#94A3B8" font-size="12" font-family="\'Cascadia Code\', Consolas, monospace">{pct:.1f}%</text>'
            f"</g>"
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="205" viewBox="0 0 1200 205" role="img" aria-label="QingYan1012 GitHub Telemetry">
  <defs>
    <linearGradient id="dashBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#080E1C"/>
      <stop offset="100%" stop-color="#0D162B"/>
    </linearGradient>
    <clipPath id="langBarClip">
      <rect x="0" y="0" width="390" height="10" rx="5"/>
    </clipPath>
  </defs>

  <rect width="1200" height="205" rx="16" fill="url(#dashBg)" stroke="#1E293B" stroke-width="1.5"/>
  <text x="26" y="34" fill="#7DD3FC" font-size="13" font-weight="700" font-family="\'Cascadia Code\', Consolas, monospace">
    GITHUB TELEMETRY // @{esc(stats.username)}
  </text>
  <text x="1174" y="34" text-anchor="end" fill="#64748B" font-size="11.5" font-family="\'Cascadia Code\', Consolas, monospace">
    SYNCED {esc(stats.updated_at)}
  </text>

  {"".join(metric_cards)}

  <!-- Right Language Breakdown Panel -->
  <g transform="translate(756, 54)">
    <rect width="420" height="122" rx="12" fill="#0B1324" stroke="#38BDF8" stroke-opacity="0.25" stroke-width="1.2"/>
    <text x="16" y="24" fill="#94A3B8" font-size="11" font-weight="700" font-family="\'Cascadia Code\', Consolas, monospace">
      PRIMARY LANGUAGES (ORIGINAL REPOS)
    </text>
    <g transform="translate(15, 34)" clip-path="url(#langBarClip)">
      {"".join(segments)}
    </g>
    <g transform="translate(15, 22)">
      {"".join(legend)}
    </g>
  </g>
</svg>
'''


def render_tech_stack() -> str:
    columns = [
        (
            "FRONTEND &amp; CROSS-PLATFORM",
            "#38BDF8",
            ("TypeScript", "React 19", "Vue 3", "Tailwind v4", "Tauri v2", "Android / iOS"),
        ),
        (
            "BACKEND &amp; SYSTEMS",
            "#F97316",
            ("Python", "Rust", "FastAPI", "Node.js", "UDP/RTP Proxy", "FFmpeg / HLS"),
        ),
        (
            "DATA, GIS &amp; AI WORKFLOWS",
            "#34D399",
            ("AI Agents", "OvitalMap / GIS", "XYZ / WMTS", "Playwright / OCR", "GitHub Actions", "Docker / Linux"),
        ),
    ]

    panels = []
    for idx, (title, accent, items) in enumerate(columns):
        px = 24 + idx * 392
        pills = []
        for j, item in enumerate(items):
            col = j % 2
            row = j // 2
            ix = 16 + col * 170
            iy = 52 + row * 38
            pills.append(
                f'<g transform="translate({ix}, {iy})">'
                f'<rect width="160" height="28" rx="8" fill="#0F172A" stroke="{accent}" stroke-opacity="0.35" stroke-width="1"/>'
                f'<circle cx="13" cy="14" r="3.5" fill="{accent}"/>'
                f'<text x="23" y="18" fill="#E2E8F0" font-size="11.5" font-weight="600" font-family="\'Segoe UI\', system-ui, sans-serif">{esc(item)}</text>'
                f"</g>"
            )
        panels.append(
            f'<g transform="translate({px}, 48)">'
            f'<rect width="368" height="174" rx="12" fill="#0B1324" stroke="#1E293B" stroke-width="1.2"/>'
            f'<text x="16" y="28" fill="{accent}" font-size="11.5" font-weight="700" font-family="\'Cascadia Code\', Consolas, monospace">{title}</text>'
            f'<line x1="16" y1="38" x2="352" y2="38" stroke="#1E293B" stroke-width="1"/>'
            f'{"".join(pills)}'
            f"</g>"
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="242" viewBox="0 0 1200 242" role="img" aria-label="QingYan1012 Tech Stack Matrix">
  <rect width="1200" height="242" rx="16" fill="#080E1C" stroke="#1E293B" stroke-width="1.5"/>
  <text x="26" y="32" fill="#7DD3FC" font-size="13" font-weight="700" font-family="\'Cascadia Code\', Consolas, monospace">
    ENGINEERING MATRIX // TECH STACK &amp; DOMAINS
  </text>
  {"".join(panels)}
</svg>
'''


def render_project_card(project: FeaturedProject, stars: int) -> str:
    lang_color = LANG_COLORS.get(project.language, "#94A3B8")
    tag_svg = []
    tx = 24
    for tag in project.tags:
        tw = max(56, len(tag) * 7.8 + 20)
        tag_svg.append(
            f'<g transform="translate({tx}, 136)">'
            f'<rect width="{tw:.0f}" height="24" rx="6" fill="#0F172A" stroke="#334155" stroke-width="1"/>'
            f'<text x="{tw / 2:.1f}" y="16" text-anchor="middle" fill="#CBD5E1" font-size="11.5" font-weight="600" '
            f'font-family="\'Cascadia Code\', Consolas, monospace">{esc(tag)}</text>'
            f"</g>"
        )
        tx += int(tw) + 8

    star_text = f"★ {stars}" if stars > 0 else "OPEN SOURCE"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="580" height="182" viewBox="0 0 580 182" role="img" aria-label="{esc(project.title)}">
  <defs>
    <linearGradient id="cardBg-{esc(project.slug)}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#091020"/>
      <stop offset="100%" stop-color="#0F1930"/>
    </linearGradient>
  </defs>
  <rect width="580" height="182" rx="14" fill="url(#cardBg-{esc(project.slug)})" stroke="{project.accent}" stroke-opacity="0.36" stroke-width="1.4"/>
  <rect x="0" y="18" width="4" height="44" rx="2" fill="{project.accent}"/>

  <!-- Header -->
  <text x="24" y="38" fill="#F8FAFC" font-size="21" font-weight="700" font-family="\'Segoe UI\', system-ui, sans-serif">
    {esc(project.title)}
  </text>
  <text x="24" y="60" fill="{project.accent}" font-size="12.5" font-weight="600" font-family="\'Cascadia Code\', Consolas, monospace">
    {esc(project.subtitle)}
  </text>

  <!-- Right Badge -->
  <g transform="translate(402, 20)">
    <rect width="156" height="26" rx="13" fill="#0F172A" stroke="{project.accent}" stroke-opacity="0.45" stroke-width="1"/>
    <text x="78" y="17" text-anchor="middle" fill="#E2E8F0" font-size="11" font-weight="600" font-family="\'Cascadia Code\', Consolas, monospace">
      {esc(project.badge)}
    </text>
  </g>

  <!-- Description -->
  <text x="24" y="96" fill="#CBD5E1" font-size="13.5" font-family="\'Segoe UI\', \'PingFang SC\', \'Microsoft YaHei\', sans-serif">
    {esc(project.description)}
  </text>

  <!-- Language & Star indicator -->
  <circle cx="30" cy="119" r="4.5" fill="{lang_color}"/>
  <text x="41" y="123" fill="#94A3B8" font-size="12" font-weight="600" font-family="\'Segoe UI\', system-ui, sans-serif">
    {esc(project.language)}
  </text>
  <text x="556" y="123" text-anchor="end" fill="#FBBF24" font-size="12" font-weight="700" font-family="\'Cascadia Code\', Consolas, monospace">
    {esc(star_text)}
  </text>

  {"".join(tag_svg)}
</svg>
'''


def generate_all(output_dir: Path, stats: ProfileStats) -> list[Path]:
    """Write all SVG assets under output_dir and return generated file paths."""
    projects_dir = output_dir / "projects"
    projects_dir.mkdir(parents=True, exist_ok=True)

    outputs: dict[Path, str] = {
        output_dir / "hero-banner.svg": render_hero_banner(stats),
        output_dir / "stats-dashboard.svg": render_stats_dashboard(stats),
        output_dir / "tech-stack.svg": render_tech_stack(),
    }
    for project in FEATURED_PROJECTS:
        stars = stats.repo_stars.get(project.slug, 0)
        outputs[projects_dir / f"{project.slug}.svg"] = render_project_card(project, stars)

    written: list[Path] = []
    for path, content in outputs.items():
        path.write_text(content, encoding="utf-8")
        written.append(path)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate GitHub profile SVGs.")
    parser.add_argument("--output-dir", default="assets", help="Target directory for SVGs.")
    parser.add_argument("--offline", action="store_true", help="Skip GitHub API call and use baseline stats.")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if args.offline or not token:
        stats = default_stats()
    else:
        try:
            stats = fetch_live_stats(USERNAME, token)
        except (urllib.error.URLError, RuntimeError, KeyError, json.JSONDecodeError) as exc:
            print(f"[warn] Live fetch failed ({exc}); falling back to baseline stats.")
            stats = default_stats()

    written = generate_all(Path(args.output_dir), stats)
    print(f"Generated {len(written)} SVG files in {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
