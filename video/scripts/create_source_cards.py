from __future__ import annotations

from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "2026-07-28" / "public" / "assets"


def svg_card(
    *,
    filename: str,
    brand: str,
    url: str,
    title: str,
    lines: list[str],
    accent: str,
    dark: bool = False,
    badge: str | None = None,
) -> None:
    bg = "#0b1220" if dark else "#ffffff"
    body = "#dbe7ff" if dark else "#1d293d"
    muted = "#9fb2d0" if dark else "#6b7890"
    chrome = "#131e32" if dark else "#f4f7fb"
    divider = "#2e415f" if dark else "#d9e1ec"
    text_lines = "\n".join(
        f'  <text x="74" y="{270 + index * 64}" fill="{body}" font-size="32" font-weight="650">{escape(line)}</text>'
        for index, line in enumerate(lines)
    )
    badge_svg = (
        f'<rect x="890" y="44" width="240" height="46" rx="23" fill="{accent}22" stroke="{accent}"/>\n'
        f'<text x="1010" y="76" fill="{accent}" text-anchor="middle" font-size="22" font-weight="800">{escape(badge)}</text>'
        if badge
        else ""
    )
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 1200 700">
<rect width="1200" height="700" rx="22" fill="{bg}"/>
<rect width="1200" height="118" rx="22" fill="{chrome}"/>
<rect y="116" width="1200" height="2" fill="{divider}"/>
<circle cx="58" cy="58" r="20" fill="{accent}"/>
<text x="58" y="67" text-anchor="middle" fill="#08101f" font-size="23" font-weight="900">{escape(brand[:1])}</text>
<text x="98" y="56" fill="{body}" font-size="27" font-weight="850">{escape(brand)}</text>
<text x="98" y="88" fill="{muted}" font-size="21">{escape(url)}</text>
{badge_svg}
<text x="74" y="184" fill="{accent}" font-size="22" font-weight="800" letter-spacing="1.5">ORIGINAL SOURCE EXCERPT</text>
<text x="74" y="236" fill="{body}" font-size="38" font-weight="900">{escape(title)}</text>
{text_lines}
<rect x="74" y="594" width="1052" height="1" fill="{divider}"/>
<text x="74" y="642" fill="{muted}" font-size="20">Rendered source excerpt · exact link preserved in sources.json</text>
</svg>
'''
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / filename).write_text(svg, encoding="utf-8")


def main() -> None:
    svg_card(
        filename="claude-techcrunch.svg",
        brand="TechCrunch",
        url="techcrunch.com · July 27, 2026",
        title="Your Claude shared chats may have ended up on Google",
        lines=[
            'Shared chats and Artifacts were reportedly “publicly searchable”.',
            'Anthropic: public links can appear in search when posted on a visible page.',
            'The report later said the results could not be reproduced.',
        ],
        accent="#f4c95d",
    )
    svg_card(
        filename="claude-help.svg",
        brand="Claude Help Center",
        url="support.claude.com · Share and unshare chats",
        title="Once a chat has been shared",
        lines=[
            'Anyone with the link can view the chat snapshot.',
            'Shared chats can be reviewed in Settings > Privacy.',
            'Use Manage shared chats to revoke a snapshot.',
        ],
        accent="#63d7ff",
    )
    svg_card(
        filename="kimi-x.svg",
        brand="Kimi.ai · @Kimi_Moonshot",
        url="x.com/Kimi_Moonshot/status/2081760186235289764",
        title="Releasing the model weights and technical report of Kimi K3",
        lines=[
            'Kimi K3 is now open-weight.',
            'Model weights and the technical report are available.',
            'Original post · July 27, 2026',
        ],
        accent="#63d7ff",
        dark=True,
        badge="ORIGINAL POST",
    )
    svg_card(
        filename="kimi-github.svg",
        brand="MoonshotAI / Kimi-K3",
        url="github.com/MoonshotAI/Kimi-K3",
        title="Open Frontier Intelligence",
        lines=[
            'Total Parameters 2.8T · Activated Parameters 104B',
            'Context Length 1048576 · Full weights released',
            'License: Kimi K3 License',
        ],
        accent="#76e0ac",
        badge="OFFICIAL REPOSITORY",
    )
    svg_card(
        filename="nvidia-alliance.svg",
        brand="NVIDIA Blog",
        url="blogs.nvidia.com/blog/open-secure-ai-alliance/",
        title="Industry Leaders Unite in Open Secure AI Alliance",
        lines=[
            'Founding partners include NVIDIA, Microsoft, Hugging Face and Cloudflare.',
            'The alliance will build and share open tools for AI safety and security.',
            'Open and closed models are discussed without inferring a joint boycott.',
        ],
        accent="#76e0ac",
        badge="OFFICIAL ANNOUNCEMENT",
    )
    svg_card(
        filename="anthropic-openweights.svg",
        brand="Anthropic · Dario Amodei",
        url="anthropic.com/news/position-open-weights-models",
        title="Our position on open-weights models",
        lines=[
            '“Anthropic has never advocated for a ban on open-weights models.”',
            'Controls: powerful chips · industrial-scale distillation · safety testing.',
            'Testing applies to sufficiently capable open and closed models.',
        ],
        accent="#f4c95d",
    )
    svg_card(
        filename="ssi-nvidia.svg",
        brand="NVIDIA Newsroom · SSI",
        url="nvidianews.nvidia.com · July 27, 2026",
        title="Long-Term Strategic Partnership",
        lines=[
            'NVIDIA made an investment in Safe Superintelligence Inc.',
            'SSI will access Vera Rubin systems and increase compute by an order of magnitude.',
            'Financial terms were not disclosed in the official release.',
        ],
        accent="#63d7ff",
        badge="OFFICIAL RELEASE",
    )
    svg_card(
        filename="reuters-ssi.svg",
        brand="Reuters",
        url="reuters.com · July 27, 2026",
        title="Nvidia to invest $5 billion in Ilya Sutskever’s AI startup",
        lines=[
            'Source says: approximately $5 billion equity investment.',
            'Official announcement confirmed the investment but disclosed no amount.',
            'This figure is media-reported, not officially announced.',
        ],
        accent="#ff8061",
        badge="MEDIA REPORT",
    )


if __name__ == "__main__":
    main()
