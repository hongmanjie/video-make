from __future__ import annotations


# Static visual fixture. Use the episode scaffold for synthesis.
AUDIO_FILE = "voiceover/template.wav"
BOUNDARY_FILE = "voiceover/template-boundaries.json"
# Template-only audition contains English model names that local Whisper renders
# as near-homophones; release episodes keep the project minimum of 0.90.
ALIGNMENT_MIN_SIMILARITY = 0.84
CAPTION_MIN_CONFIDENCE = 0.84
CAPTION_MAX_CHARS = 24
CAPTION_NUMERIC_STYLE = "arabic"
TITLE = "单热点视觉模板"
TITLE_LINES = ["一个热点", "把它讲透"]
ACCENT = "#FFD84D"
CHECKED_AT = "template-only"
TOPIC = {
    "topicId": "template-only",
    "summary": "只用于检查原创版式",
    "audienceValue": "不是可发布内容",
    "mediaPlan": {
        "mode": "process-first",
        "plannedCuts": 8,
        "requiredRoles": ["hook-proof", "entry", "step", "output", "comparison", "boundary"],
        "realProcessShown": False,
    },
}

NARRATION_SENTENCES = [
    "今天先看一件和开发者直接相关的事。",
    "Claude、DeepSeek 和 GPT 的使用成本都在变化。",
    "三款工具里有两款支持本地运行，但稳定性还得看实际测试。",
]

CAPTION_PARTS = [
    ["今天先看一件", "和开发者直接相关的事。"],
    ["Claude、DeepSeek 和 GPT", "的使用成本都在变化。"],
    ["三款工具里有两款支持本地运行，", "但稳定性还得看实际测试。"],
]

CUE_DEFS = [
    {
        "id": "template-01",
        "chapter": "01",
        "sectionKey": "hook",
        "evidenceRequired": False,
        "media": None,
        "accentTerms": ["开发者"],
    },
    {
        "id": "template-02",
        "chapter": "01",
        "sectionKey": "change",
        "evidenceRequired": False,
        "media": None,
        "accentTerms": ["Claude", "DeepSeek", "GPT"],
    },
    {
        "id": "template-03",
        "chapter": "01",
        "sectionKey": "boundary",
        "evidenceRequired": False,
        "media": None,
        "accentTerms": ["本地运行", "实际测试"],
    },
]

SOURCES = []
