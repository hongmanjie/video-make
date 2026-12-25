"""Validate the maker's directions and compile the two native TTS inputs."""
import json
import fish_delivery
import re

from fish_gateway import DEFAULT_GATEWAY_SPEED
from narration_pace import MEASURED_TRACK, NATIVE, script_facts
from podcast_take import MAGIC_A, MAGIC_B, MAGIC_ID, LOCAL_PRESETS, boundary, inputs

LEGACY_ROUTE = "fish-first-directed-v1"
ROUTE = "fish-first-directed-v2"
PLAN = "input/tts-direction.json"
FISH = "fish-drama-3-gateway"
LOCAL = "voxcpm2-local"
RECEIPT = "routed-generation.json"
FISH_SPANS = {"emphasis", "stress", "slow", "fast", "soft", "whisper", "forceful"}
DEFAULT_FISH_DIRECTION = "像跟朋友讲清一件事"
FISH_DIRECTION_GUIDE = (
    "整期默认只写第 0 句的主语气，新期后续合成组自动继承。不要每段换一种表演。"
    "开场如「像跟朋友分享一个意外的新发现」，严肃信息如「把情况讲清楚，语气克制」。",
    "正文靠原标点衔接。确有语气转换再加一处 fish，例如接实测原片时用「招呼朋友一起听听实测」。",
    "重点词最多选一处，spans.text 逐字复制朗读文本的短词或短语，tag 优先用 emphasis。",
    "fish 和 spans.text 里都写普通文字，程序负责生成方括号与成对标签。未填写组首时会补自然讲述。",
)
VOICES = {"longanhuan-ultimate-20261203", "magic-voice-ultimate-20261204"}
PACE_CUE_RE = re.compile(r"语速|快|慢|节奏|faster|slower|brisk|pace", re.IGNORECASE)
TIMBRE_CUE_RE = re.compile(r"原声|参考音色|腔调|魔性|本色", re.IGNORECASE)
ROBOTIC_FISH_RE = re.compile(r"放慢|不要赶|别赶|保持均匀|不要越念越快|读完整|念清楚|略作停顿|稍作停顿|情绪压低")


def format_voxcpm_control(instruction, *, pace_target=5.8, voice_id=None):
    """Keep VoxCPM2 controllable cloning close to reference timbre and target pace."""
    base = str(instruction or "").strip()
    prefixes = []
    if not TIMBRE_CUE_RE.search(base):
        if voice_id == "magic-voice-ultimate-20261204":
            prefixes.append("保留参考原声与魔性腔调")
        elif voice_id:
            prefixes.append("贴近参考原声")
    if not PACE_CUE_RE.search(base) and isinstance(pace_target, (int, float)):
        if pace_target >= 5.8:
            prefixes.append("语速较快连贯")
        elif pace_target >= 5.5:
            prefixes.append("语速稍快连贯")
    parts = [*prefixes, base] if base else prefixes
    return "，".join(parts)


def enabled(content):
    return content.get("TTS_ROUTING_POLICY") in (ROUTE, LEGACY_ROUTE, *LOCAL_PRESETS)


def validate_route(content):
    if "TTS_ROUTING_POLICY" not in content:
        return
    if content["TTS_ROUTING_POLICY"] in LOCAL_PRESETS:
        if (content.get("VOICE_ID") != MAGIC_ID or content.get("AUDIO_PACE_POLICY") != NATIVE
                or any(k in content for k in ("TTS_GATEWAY_SPEED", "TTS_CONTINUOUS_FISH", "TTS_FISH_SELECTION",
                                               "AUDIO_SPEED", "AUDIO_PACE_TARGET"))):
            raise ValueError("本地魔性配音只支持本地原声、原生语速和锁定的 12 号语气样本。")
        inputs(content["TTS_ROUTING_POLICY"])
        return
    if (not enabled(content) or content.get("AUDIO_PACE_POLICY") != MEASURED_TRACK
            or content.get("VOICE_ID") not in VOICES):
        raise ValueError("Directed narration requires the approved gateway-first policy, voice and measured pace.")
    if (content["TTS_ROUTING_POLICY"] == ROUTE
            and content.get("TTS_GATEWAY_SPEED", DEFAULT_GATEWAY_SPEED) != DEFAULT_GATEWAY_SPEED):
        raise ValueError(f"Fish 网关倍率固定为 {DEFAULT_GATEWAY_SPEED}x。恢复脚手架的 TTS_GATEWAY_SPEED。")


def direction(text, field):
    if not isinstance(text, str) or len(text) > 90 or re.search(r"[\[\]<>()（）\r\n]", text):
        raise ValueError(f"Invalid {field}: use a short plain-language delivery direction.")
    cleaned = text.strip()
    if field == "Fish direction" and cleaned:
        if len(cleaned) > 20:
            raise ValueError(f"Fish direction is too long ({len(cleaned)} chars > 20): {cleaned!r}. Use a short cue describing intent or delivery.")
        if ROBOTIC_FISH_RE.search(cleaned):
            raise ValueError(f"Fish direction contains robotic reading commands ({cleaned!r}); describe natural tone/emotion only, not pacing or pronunciation rules.")
    return cleaned


# Only dotted model versions followed by a named edition, optionally a build.
# Don't rewrite dates, numeric ranges, prices, or the editor's display text.
MODEL_CODE = re.compile(r'(?<![A-Za-z0-9_])[vV]\d+(?:\.\d+)+[-‑–][A-Za-z][A-Za-z0-9]*(?:[-‑–]\d{3,8})?(?![A-Za-z0-9_])')


def model_separator_errors(lines, heard):
    """Catch short spoken punctuation at a known join even when global ASR passes."""
    errors=[]
    for line in lines:
        for code in MODEL_CODE.findall(line):
            words=re.split('[-‑–]',code.lower().replace('.',''))
            for a,b in zip(words,words[1:]):
                match=re.search(re.escape(a)+r'(?:逗号?|斗|横杠|杠|减号|连接符)'+re.escape(b[:4]),heard.lower())
                if match:
                    errors.append(dict(model=code,heard=match.group(0),offset=match.start()))
    return errors


def fish_line(text, row, *, separate_models=False):
    fish = direction(row.get("fish", ""), "Fish direction")
    spans = []
    items = row.get("spans", [])
    if not isinstance(items, list):
        raise ValueError("Fish spans must be a list.")
    for span in items:
        if not isinstance(span, dict):
            raise ValueError("Each Fish span must specify exact text and a tag.")
        phrase, tag = span.get("text"), span.get("tag")
        if (not isinstance(phrase, str) or not phrase.strip() or text.count(phrase) != 1
                or tag not in FISH_SPANS or re.search(r"[\[\]<>]", phrase)):
            raise ValueError(f"Fish span must select a unique exact phrase with a supported tag: {span!r}")
        start = text.index(phrase)
        spans.append((start, start + len(phrase), tag))
    spans.sort()
    if any(left[1] > right[0] for left, right in zip(spans, spans[1:])):
        raise ValueError("Fish spans must not overlap.")
    if separate_models:
        # Same-length substitutions keep emphasis boundaries exact.
        text=MODEL_CODE.sub(lambda m: re.sub('[-‑–]', ' ', m[0]),text)
    for start, end, tag in reversed(spans):
        text = f"{text[:start]}<{tag}>{text[start:end]}</{tag}>{text[end:]}"
    return f"[{fish}] {text}" if fish else text


def compile_plan(episode, content, chunks, spoken_sentences):
    path = episode / PLAN
    if not path.is_file():
        raise ValueError(f"Write {PLAN} after locking narration. See references/tts-direction.md.")
    plan = json.loads(path.read_text(encoding="utf-8-sig"))
    _, text_sha = script_facts(content)
    if plan.get("version") != 1 or plan.get("narrationSha256") != text_sha:
        raise ValueError(f"{PLAN} must bind the current locked narration SHA-256.")
    rows = plan.get("sentences")
    if not isinstance(rows, list):
        raise ValueError("Direction plan sentences must be a list.")
    if content.get("TTS_ROUTING_POLICY") in LOCAL_PRESETS:
        validate_route(content)
        if plan.get("preset") != content["TTS_ROUTING_POLICY"] or rows:
            raise ValueError("本地魔性配音按参考音续读，请重新生成本期空指令计划，勿添加 Fish 标签。")
        if [i for chunk in chunks for i in chunk["sentenceIndexes"]] != list(range(len(spoken_sentences))):
            raise ValueError("Local narration must cover the locked sentences once and in order.")
        result = []
        for chunk in chunks:
            if (not chunk["sentenceIndexes"] or "fishText" in chunk or
                    chunk["text"] != "".join(spoken_sentences[i].strip() for i in chunk["sentenceIndexes"])):
                raise ValueError("Local spoken text differs from the locked reading.")
            preset = content["TTS_ROUTING_POLICY"]
            item = {"localInstruction":"", "localPreset":preset}
            if preset == MAGIC_B:
                item["boundaryMs"] = boundary(len(result),len(chunks))
            result.append(item)
        return result
    entries = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each direction row must identify a locked sentence index.")
        index = row.get("index")
        if type(index) is not int or not 0 <= index < len(spoken_sentences) or index in entries:
            raise ValueError("Use distinct zero-based locked sentence indexes in the TTS direction plan.")
        if row.keys() - {"index", "fish", "spans", "local"}:
            raise ValueError("Use the documented Fish and VoxCPM2 direction fields.")
        entries[index] = row
    compiled = []
    use_current_directions = content.get("TTS_ROUTING_POLICY") == ROUTE
    continuous = use_current_directions and content.get("TTS_CONTINUOUS_FISH")
    match_delivery = continuous and fish_delivery.applies(content)
    fallback = fish_delivery.DIRECTION if match_delivery else DEFAULT_FISH_DIRECTION
    base = (direction(entries.get(0, {}).get("fish", ""), "Fish direction") if continuous else "") or fallback
    for chunk in chunks:
        indexes = chunk["sentenceIndexes"]
        if not indexes:
            raise ValueError(f"{chunk['chunkId']}: TTS group has no locked sentences.")
        lines = [spoken_sentences[i].strip() for i in indexes]
        group = [entries.get(i, {}) for i in indexes]
        if continuous and direction(group[0].get("fish", ""), "Fish direction") not in ("", base):
            raise ValueError(f"{chunk['chunkId']}: 同一段讲述沿用首句主语气，去掉新的组首 fish。确需转折时在组内标一次。")
        if use_current_directions and not direction(group[0].get("fish", ""), "Fish direction"):
            group[0] = {**group[0], "fish": base}
        tagged = [fish_line(line, row, separate_models=content.get('TTS_MODEL_SEPARATORS',False))
                  for line, row in zip(lines, group)]
        if use_current_directions:
            if sum(bool(row.get("fish", "").strip()) for row in group) > 2:
                raise ValueError(f"{chunk['chunkId']}: 保留组首语气，仅在演法改变处补一条 fish。删掉其余语气标签。")
            if sum(len(row.get("spans", [])) for row in group) > 1:
                raise ValueError(f"{chunk['chunkId']}: 选一个最值得听众记住的短语作为 spans，正文靠原标点衔接。")
        local = list(dict.fromkeys(
            filter(None, (direction(entries.get(i, {}).get("local", ""), "VoxCPM2 direction") for i in indexes))))
        fish = "".join(tagged)
        if tagged == lines:
            raise ValueError(f"{chunk['chunkId']}: write Fish directions for this complete group in {PLAN}.")
        local_instruction = "；".join(local)
        if len(fish) > 500 or len(local_instruction) > 120:
            raise ValueError(f"{chunk['chunkId']}: shorten the directions or use complete shorter sentence groups.")
        record = {"fishText": fish, "localInstruction": local_instruction}
        if match_delivery:
            record["deliveryAnchorSha256"] = fish_delivery.ANCHOR_SHA
        compiled.append(record)
    return compiled



def main():
    import argparse
    from episode_content import load_namespace
    from episode_paths import resolve_episode_dir
    from voiceover_pipeline import atomic_json, read_json

    parser = argparse.ArgumentParser(description="List locked narration and initialize its director plan.")
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    episode = resolve_episode_dir(None, args.date)
    content = load_namespace(episode / "script/content.py")
    if not enabled(content):
        parser.error("This episode must explicitly use the directed gateway-first policy.")
    lock = read_json(episode / "data/narration_lock.json")
    _, digest = script_facts(content)
    if lock.get("status") != "passed" or lock.get("narrationTextSha256") != digest:
        parser.error("Lock the current narration before writing delivery directions.")
    path = episode / PLAN
    use_current_directions = content["TTS_ROUTING_POLICY"] == ROUTE
    if content["TTS_ROUTING_POLICY"] in LOCAL_PRESETS:
        validate_route(content)
        plan = {"version": 1, "narrationSha256": digest, "preset": content["TTS_ROUTING_POLICY"], "sentences": []}
        if path.exists() and read_json(path).get("sentences"):
            parser.error("已有手写指令，请核实本期选择后归档原计划。")
        if not path.exists() or read_json(path) != plan:
            atomic_json(path, plan)
        print(json.dumps(dict(plan, prompt=inputs(content["TTS_ROUTING_POLICY"])["prompt_wav_path"],
                              note=("本地魔性 B" if plan["preset"] == MAGIC_B else "本地魔性 A")+" 已就绪。无需填写语气标签，成音保持原速。"), ensure_ascii=False))
        return
    if not path.is_file():
        opening = fish_delivery.DIRECTION if fish_delivery.applies(content) else DEFAULT_FISH_DIRECTION
        initial = [{"index": 0, "fish": opening}] if use_current_directions else []
        atomic_json(path, {"version": 1, "narrationSha256": digest, "sentences": initial})
    report = {"path": str(path), "narrationSha256": digest, "sentences": [
        {"index": index, "text": text} for index, text in enumerate(content["NARRATION_SENTENCES"])
    ]}
    if use_current_directions:
        report["gatewaySpeed"] = DEFAULT_GATEWAY_SPEED
        report["directionGuide"] = FISH_DIRECTION_GUIDE
        report["example"] = [{"index": 0, "fish": "像跟朋友分享一个意外的新发现"}]
        if fish_delivery.applies(content):
            report["deliveryReference"] = str(fish_delivery.ANCHOR)
            report["directionGuide"] = [
                "先听 deliveryReference。第一句就像在跟朋友分享刚发现的反差，明亮有劲，数据段延续这种状态。"
                "默认保留第 0 句的主语气，后续组继承。严肃话题保留清晰、有起伏的讲述，收起调侃。",
                "首句有明确反差时优先给这个词一次 emphasis。不要等到最后一组才把情绪提起来。",
                *FISH_DIRECTION_GUIDE[1:]]
            report["example"] = [{"index": 0, "fish": fish_delivery.DIRECTION}]
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
