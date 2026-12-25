from __future__ import annotations

import argparse
from html import escape
from pathlib import Path

from episode_paths import PROJECT_DIR, validate_date


CARDS = [
    {
        "filename": "openai-incident.svg",
        "brand": "OpenAI",
        "url": "openai.com · Hugging Face model evaluation security incident",
        "title": "The model involved was an internal research prototype",
        "lines": [
            "No models planned for an upcoming release were involved.",
            "The internal-only model was never intended for public release.",
            "OpenAI restricted the model and updated the investigation.",
        ],
        "translation": "中文提示：涉事模型并非原计划即将发布的模型",
        "accent": "#f06a45",
    },
    {
        "filename": "reuters-openai.svg",
        "brand": "Reuters",
        "url": "reuters.com · July 29, 2026",
        "title": "OpenAI's Sam Altman discusses rogue agent with US senators",
        "lines": [
            "Trump: “We're looking at controls.”",
            "Sam Altman met senators and discussed the hack.",
            "No specific AI-control plan was announced.",
        ],
        "translation": "中文翻译：特朗普称正在考虑相关管控；Altman 与参议员讨论事故",
        "accent": "#f06a45",
        "badge": "MEDIA REPORT",
    },
    {
        "filename": "reuters-zuckerberg.svg",
        "brand": "Reuters",
        "url": "reuters.com · July 29, 2026",
        "title": "Zuckerberg warns against curbs on Chinese AI models",
        "lines": [
            "Blocking Chinese models is “not an effective solution”.",
            "The report directly discusses the recent Kimi K3 debate.",
            "Meta's position does not decide US policy.",
        ],
        "translation": "中文翻译：封禁中国模型不是有效方案；Kimi K3 成为讨论焦点",
        "accent": "#287ea5",
        "badge": "MEDIA REPORT",
    },
    {
        "filename": "zuckerberg-wsj.svg",
        "brand": "The Wall Street Journal",
        "url": "wsj.com/opinion · July 28, 2026",
        "title": "The AI Future Is for Everyone",
        "lines": [
            "By Mark Zuckerberg",
            "“Centralized power stifles human potential.”",
            "A signed opinion about broad access to AI.",
        ],
        "translation": "中文翻译：集中化权力会压制人的潜力",
        "accent": "#7863ad",
        "badge": "SIGNED OPINION",
    },
    {
        "filename": "openai-academic.svg",
        "brand": "OpenAI",
        "url": "openai.com · July 29, 2026",
        "title": "Accelerating scientific discovery with ChatGPT",
        "lines": [
            "100,000 researchers at selected academic institutions.",
            "Starting with 10,000 researchers this summer.",
            "Access includes GPT-5.6 Sol Pro and up to four collaborators.",
        ],
        "translation": "中文提示：计划十万人，今夏首批一万人，限入选学术机构",
        "accent": "#3e9a76",
        "badge": "OFFICIAL ANNOUNCEMENT",
    },
    {
        "filename": "chatgpt-apply.svg",
        "brand": "ChatGPT",
        "url": "chatgpt.com/sophia/verification",
        "title": "Academic Researchers · Get started",
        "lines": [
            "Sign in to continue.",
            "Institutional affiliation and eligibility verification are required.",
            "No account information is shown in this video.",
        ],
        "translation": "中文提示：需要登录并验证学术机构资格",
        "accent": "#e5ad3d",
        "badge": "APPLICATION ENTRY",
    },
    {
        "filename": "github-changelog.svg",
        "brand": "GitHub Changelog",
        "url": "github.blog/changelog · July 1, 2026",
        "title": "GitHub Models is being fully retired on July 30, 2026",
        "lines": [
            "GitHub Models applies to everyone, including existing customers.",
            "Playground, model catalog, inference API and BYOK will close.",
            "Alternatives: Microsoft Foundry and GitHub Copilot.",
        ],
        "translation": "中文提示：所有客户受影响；模型调用迁移 Foundry，GitHub 编程考虑 Copilot",
        "accent": "#d34e4e",
        "badge": "OFFICIAL CHANGELOG",
    },
]


def render_card(spec: dict[str, str], destination: Path) -> None:
    # This SVG is the complete evidence image. Keep translation and any
    # status wording inside the asset; Remotion must only render this image.
    accent = spec["accent"]
    lines = spec["lines"]
    text_lines = "\n".join(
        f'<text x="76" y="{285 + index * 70}" fill="#202735" font-size="31" font-weight="700">{escape(line)}</text>'
        for index, line in enumerate(lines)
    )
    badge = spec.get("badge", "")
    badge_svg = (
        f'<rect x="890" y="44" width="242" height="46" rx="23" fill="{accent}18" stroke="{accent}"/>\n'
        f'<text x="1011" y="75" fill="{accent}" text-anchor="middle" font-size="19" font-weight="850">{escape(badge)}</text>'
        if badge
        else ""
    )
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 1200 700">
<rect width="1200" height="700" rx="24" fill="#fffdf8"/>
<rect width="1200" height="120" rx="24" fill="#eef1f4"/>
<rect y="118" width="1200" height="2" fill="#d8d2c6"/>
<circle cx="58" cy="60" r="21" fill="{accent}"/>
<text x="58" y="68" text-anchor="middle" fill="#fffdf8" font-size="22" font-weight="900">{escape(spec["brand"][:1])}</text>
<text x="98" y="56" fill="#202735" font-size="27" font-weight="900">{escape(spec["brand"])}</text>
<text x="98" y="88" fill="#6d7480" font-size="20">{escape(spec["url"])}</text>
{badge_svg}
<text x="76" y="185" fill="{accent}" font-size="20" font-weight="850" letter-spacing="2">SOURCE EXCERPT · ORIGINAL WORDING</text>
<text x="76" y="237" fill="#202735" font-size="37" font-weight="900">{escape(spec["title"])}</text>
{text_lines}
<rect x="76" y="590" width="1048" height="1" fill="#d8d2c6"/>
<text x="76" y="637" fill="#287ea5" font-size="24" font-weight="800">{escape(spec["translation"])}</text>
<text x="76" y="672" fill="#6d7480" font-size="17">来源链接见 sources.json；画面仅展示来源摘录。</text>
</svg>'''
    destination.write_text(svg, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Legacy synthetic source-card generator (disabled for releases)."
    )
    parser.add_argument("--date", required=True)
    parser.parse_args()
    raise SystemExit(
        "Synthetic source cards are disabled. Capture a real X/news page screenshot "
        "or a real product/image asset and place a PNG/JPG/WEBP in public/assets/."
    )


if __name__ == "__main__":
    main()
