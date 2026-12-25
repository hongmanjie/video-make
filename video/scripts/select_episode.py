from __future__ import annotations

import argparse
import json

from episode_paths import PROJECT_DIR, validate_date
from release_check import validate_pre_render, write_report
from create_episode import copy_shared_fonts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True, help="选择 YYYY-MM-DD 期")
    args = parser.parse_args()
    episode_date = validate_date(args.date)
    episode_dir = PROJECT_DIR / episode_date
    public_dir = episode_dir / "public"

    gate_errors, gate_facts = validate_pre_render(episode_dir)
    gate_status = "failed" if gate_errors else "passed"
    write_report(episode_dir, "pre-render", gate_status, gate_errors, gate_facts)
    if gate_errors:
        raise SystemExit(
            "Cannot select episode because the pre-render release gate failed:\n- "
            + "\n- ".join(gate_errors)
        )

    copy_shared_fonts(public_dir)
    cover_data_path = public_dir / "cover-data.json"
    if cover_data_path.exists():
        cover_data = json.loads(cover_data_path.read_text(encoding="utf-8"))
    else:
        cover_data = {
            "date": episode_date.replace("-", "."),
            "brand": "AI 资源速递",
            "tag": "本期 AI 热点",
            "titleLine1": "替换标题",
            "titleLine2": "替换标题",
            "subtitle": "关键词 · 关键词",
            "tags": ["热点一", "热点二"],
            "bottomLine": "请在封面 brief 中替换为事实结论",
            "icons": [],
            "landscapeAsset": "assets/cover-base-landscape.png",
            "portraitAsset": "assets/cover-base-portrait.png",
        }

    required = (
        public_dir / "captions.json",
        public_dir / "cue.json",
        public_dir / "sources.json",
    )
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise SystemExit(
            "Cannot select episode; missing public files:\n" + "\n".join(missing)
        )

    (PROJECT_DIR / "episode.config.json").write_text(
        json.dumps({"activeDate": episode_date}, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )

    relative_public = f"../{episode_date}/public"
    (PROJECT_DIR / "src" / "episode-data.ts").write_text(
        "\n".join(
            [
                f'import captionsData from "{relative_public}/captions.json";',
                f'import cueDataJson from "{relative_public}/cue.json";',
                "",
                "export { captionsData, cueDataJson };",
                "",
            ]
        ),
        encoding="utf-8",
    )
    (PROJECT_DIR / "src" / "cover-data.ts").write_text(
        f'import coverDataJson from "{relative_public}/cover-data.json";\n'
        'export const coverData = coverDataJson;\n',
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "activeDate": episode_date,
                "episodeDir": str(episode_dir),
                "publicDir": str(public_dir),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
