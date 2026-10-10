#!/usr/bin/env python3
"""detect.py: Deterministic detector and scrubber for AI writing patterns.

Supports Chinese and English prose. Uses only Python standard library.
Accepts input from a file path or stdin. Emits structured JSON by default,
or cleaned text when invoked with --clean.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import unicodedata
from typing import Any, Dict, List, Tuple

# ---------------------------------------------------------------------------
# Invisible / Zero-width / Non-standard characters
# ---------------------------------------------------------------------------
INVISIBLE_CHARS = {
    0x200B: "ZERO WIDTH SPACE",
    0x200C: "ZERO WIDTH NON-JOINER",
    0x200D: "ZERO WIDTH JOINER",
    0x2060: "WORD JOINER",
    0xFEFF: "ZERO WIDTH NO-BREAK SPACE (BOM)",
    0x00AD: "SOFT HYPHEN",
    0x200E: "LEFT-TO-RIGHT MARK",
    0x200F: "RIGHT-TO-LEFT MARK",
}

NONSTANDARD_SPACES = {
    0x00A0: "NO-BREAK SPACE",
    0x2000: "EN QUAD",
    0x2001: "EM QUAD",
    0x2002: "EN SPACE",
    0x2003: "EM SPACE",
    0x2004: "THREE-PER-EM SPACE",
    0x2005: "FOUR-PER-EM SPACE",
    0x2006: "SIX-PER-EM SPACE",
    0x2007: "FIGURE SPACE",
    0x2008: "PUNCTUATION SPACE",
    0x2009: "THIN SPACE",
    0x200A: "HAIR SPACE",
    0x202F: "NARROW NO-BREAK SPACE",
    0x3000: "IDEOGRAPHIC SPACE",
}

# ---------------------------------------------------------------------------
# Detection Pattern Catalog (Chinese & English)
# ---------------------------------------------------------------------------

PATTERNS: List[Dict[str, Any]] = [
    # --- Chinese Buzzwords & High-frequency AI Jargon (P1) ---
    {
        "id": "zh_ai_buzzwords",
        "family": "lexical",
        "severity": "P1",
        "weight": 2.5,
        "label": "中文AI高频词/黑话",
        "regex": re.compile(
            r"(?:赋能|认知升级|长期主义|底层逻辑|关键抓手|颗粒度|抓手|对齐|重构|"
            r"升维|降维打击|顶层设计|范式转移|破局|破圈|穿透|倒逼|解法|路径|场域|"
            r"体感|温差|深度链接|价值沉淀|打法|心智|壁垒|赋能于)"
        ),
        "advice": "换用日常具体动词和事实描述，避免空洞的互联网黑话。",
    },
    # --- Significance Inflation (P0/P1) ---
    {
        "id": "significance_inflation",
        "family": "rhetorical",
        "severity": "P1",
        "weight": 3.0,
        "label": "意义膨胀/拔高帽子",
        "regex": re.compile(
            r"(?:标志着|反映了更广泛的趋势|为未来奠定(?:了)?基础|关键转折点|深刻变革|"
            r"具有里程碑意义|不可磨灭的印记|不可忽视的地位|具有划时代意义|"
            r"stands? as a testament|is a testament to|vital role|pivotal moment|"
            r"underscores? its importance|marking a turning point|indelible mark)"
        ),
        "advice": "删去宏大帽子，直接说明具体做了什么、产生了什么具体数字或结果。",
    },
    # --- Superficial -ing / Tail Clauses (P1) ---
    {
        "id": "superficial_tail",
        "family": "rhetorical",
        "severity": "P1",
        "weight": 2.5,
        "label": "浅薄伴随尾句/象征性总结",
        "regex": re.compile(
            r"(?:从而展现了|彰显了|反映了|体现了|进一步巩固了|为.*注入了新活力|"
            r"为其增添了独特的魅力|谱写了新篇章|"
            r",\s*(?:highlighting|reflecting|symbolizing|emphasizing|underscoring|"
            r"showcasing|fostering|cultivating|embodying|exemplifying)\b)"
        ),
        "advice": "删除无信息的抒情伴随尾句；若有真实结果，改用具体事实独立成句。",
    },
    # --- Negative Parallelisms & Tailing Negations (P1) ---
    {
        "id": "negative_parallelism",
        "family": "rhetorical",
        "severity": "P1",
        "weight": 2.0,
        "label": "否定排比/尾部否定",
        "regex": re.compile(
            r"(?:不仅是[^。！？\n]{1,30}?更是|"
            r"不是[^。！？\n]{1,30}?而是|"
            r"不仅不仅[^。！？\n]{1,30}?而且|"
            r"没有多余的[^。！？\n]{1,20}?只有|"
            r"不搞噱头[^。！？\n]{1,20}?只做|"
            r"it'?s not (?:just|merely) [^.,\n]{2,30}? it'?s|"
            r"not only [^.,\n]{2,30}? but (?:also )?|"
            r",\s*no (?:guessing|waste|fluff|hassle|stress|jargon)\b)"
        ),
        "advice": "直接陈述事实，避免用否定排比制造对立煽动情绪。",
    },
    # --- Vague Attribution (P0) ---
    {
        "id": "vague_attribution",
        "family": "factual",
        "severity": "P0",
        "weight": 3.5,
        "label": "模糊归因/空壳背书",
        "regex": re.compile(
            r"(?:专家认为|行业报告显示|观察者指出|有数据显示|研究表明|据不完全统计|"
            r"业内人士透露|市场分析认为|"
            r"experts? (?:argue|believe|say|claim|note|suggest)|"
            r"industry (?:reports?|observers?|analysts?)|"
            r"studies suggest|researchers? have found|it is widely believed)\b"
        ),
        "advice": "指明具体姓名、机构与时间；若无出处则直接删除引言，直接讲事实。",
    },
    # --- Formulaic Introductions (P1) ---
    {
        "id": "formulaic_intro",
        "family": "structural",
        "severity": "P1",
        "weight": 3.0,
        "label": "公式化开头/万能开头",
        "regex": re.compile(
            r"(?:^|\n)\s*(?:在当今(?:快速发展的)?(?:时代|社会|世界)|"
            r"随着(?:互联网|人工智能|技术|社会|科技|数字化)的(?:飞速|迅速|蓬勃)?发展|"
            r"本文将从.*(?:角度|维度|方面)|本文将深入探讨|"
            r"in today'?s (?:fast-paced|rapidly evolving|digital) world|"
            r"in an era (?:where|of)|this article (?:explores|delves into))\b"
        ),
        "advice": "删除套话开头，第一句话直接抛出最具价值的事实或核心论点。",
    },
    # --- Formulaic Conclusions (P1) ---
    {
        "id": "formulaic_conclusion",
        "family": "structural",
        "severity": "P1",
        "weight": 2.5,
        "label": "公式化结尾/强迫总结",
        "regex": re.compile(
            r"(?:综上所述|总而言之|总的来说|展望未来.*充满希望|希望这篇.*对你有所帮助|"
            r"in conclusion|to sum up|all in all|the future looks bright)\b"
        ),
        "advice": "删去总结陈词；文章应当在最后一个具体事实或结论处自然收尾。",
    },
    # --- Promotional & Hyperbolic Tone (P1) ---
    {
        "id": "promotional_tone",
        "family": "register",
        "severity": "P1",
        "weight": 2.0,
        "label": "宣传腔/形容词堆砌",
        "regex": re.compile(
            r"(?:充满活力的|令人叹为观止的|开创性的|卓越的|无与伦比的|风景如画的|"
            r"独树一帜的|深厚的文化底蕴|得天独厚的优势|"
            r"vibrant community|rich cultural heritage|breathtaking|stunning|"
            r"picturesque|world-class|unparalleled|groundbreaking)\b"
        ),
        "advice": "删掉修饰形容词，用具体事实、动作和量化指标说话。",
    },
    # --- Chatbot Artifacts (P0) ---
    {
        "id": "chatbot_artifacts",
        "family": "register",
        "severity": "P0",
        "weight": 4.0,
        "label": "聊天机器人遗留语",
        "regex": re.compile(
            r"(?:当然(?:！|!)?|你说得对|请告诉我|希望这对你有帮助|随时问我|"
            r"希望以上内容|作为一名AI|作为一个人工智能语言模型|"
            r"i hope this helps|feel free to ask|happy to help|"
            r"as an? (?:ai|llm|large language model))\b",
            re.IGNORECASE,
        ),
        "advice": "完全删除一切助手口吻和交互残留短语。",
    },
    # --- Prompt Echo (P1) ---
    {
        "id": "prompt_echo",
        "family": "structural",
        "severity": "P1",
        "weight": 2.0,
        "label": "首句复述提示词 (Prompt Echo)",
        "regex": re.compile(
            r"(?:^|\n)\s*(?:关于您提到的.*(?:问题|要求|内容)|"
            r"在探讨.*这个问题时|针对.*的讨论|对于.*的改写|围绕.*的主题)\b"
        ),
        "advice": "不要复述提问背景，直接开始正文。",
    },
    # --- Diff-Anchored Writing (P1) ---
    {
        "id": "diff_anchored",
        "family": "structural",
        "severity": "P1",
        "weight": 2.0,
        "label": "基于改动的写作 (Diff-Anchored)",
        "regex": re.compile(
            r"(?:与(?:以往|之前|旧版)相比|本次更新(?:引入|带来)了|我们现在增加了|"
            r"unlike the previous version|we'?ve now added|has been updated to)\b"
        ),
        "advice": "描述事物本身的现状与机理，不要把它写成更新日志。",
    },
    # --- English Tier 1 AI Lexicon (P1) ---
    {
        "id": "en_tier1_vocab",
        "family": "lexical",
        "severity": "P1",
        "weight": 2.0,
        "label": "英文高频AI词汇",
        "regex": re.compile(
            r"\b(?:delv(?:e|es|ed|ing)|leverag(?:e|es|ed|ing)|utiliz(?:e|es|ed|ing)|"
            r"tapestry|pivotal|multifaceted|transformative|paradigm|foster(?:s|ed|ing)?|"
            r"bolster(?:s|ed|ing)?|holistic|navigat(?:e|es|ed|ing)|seamless(?:ly)?|"
            r"robust|myriad|plethora|testament|underscore(?:s|ed|ing)?)\b",
            re.IGNORECASE,
        ),
        "advice": "用简单、具体的动词和名词替换此类过度膨胀的英文书面词。",
    },
    # --- Copula Avoidance (P2) ---
    {
        "id": "copula_avoidance",
        "family": "lexical",
        "severity": "P2",
        "weight": 1.5,
        "label": "系动词回避 (serves as/boasts)",
        "regex": re.compile(
            r"\b(?:serves? as|functions? as|stands? as|boasts?|features? (?:a|an|the))\b",
            re.IGNORECASE,
        ),
        "advice": "直接使用 is / has 等自然系动词，不要使用膨胀动词。",
    },
    # --- Excessive Dash Overuse (P2) ---
    {
        "id": "dash_overuse",
        "family": "typography",
        "severity": "P2",
        "weight": 1.5,
        "label": "破折号过度使用",
        "regex": re.compile(r"(?:——|—|--|–)"),
        "advice": "减少破折号频率，每500-1000字不超过1处；改用逗号、句号或独立句子。",
    },
]

# ---------------------------------------------------------------------------
# Text Extraction & Segmentation
# ---------------------------------------------------------------------------


def split_sentences(text: str) -> List[str]:
    """Split text into sentences across Chinese and English prose."""
    # Split by Chinese and English terminal punctuation and double newlines
    raw_parts = re.split(r"([。！？!?\n]+)", text)
    sentences: List[str] = []
    accum = ""
    for part in raw_parts:
        accum += part
        if re.search(r"[。！？!?\n]", part):
            s = accum.strip()
            if s:
                sentences.append(s)
            accum = ""
    if accum.strip():
        sentences.append(accum.strip())
    return [s for s in sentences if len(s) > 1]


def count_words_and_chars(text: str) -> Tuple[int, int]:
    """Count words (Latin tokens) and CJK characters."""
    # Strip markdown code blocks first
    clean = re.sub(r"```[\s\S]*?```", "", text)
    clean = re.sub(r"`[^`\n]+`", "", clean)

    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", clean))
    latin_words = len(re.findall(r"\b[a-zA-Z0-9_-]+\b", clean))
    total_tokens = cjk_chars + latin_words
    return total_tokens, cjk_chars


def calculate_length_cv(sentences: List[str]) -> Tuple[float, float, float]:
    """Calculate mean sentence length and coefficient of variation (CV = std / mean)."""
    if not sentences:
        return 0.0, 0.0, 0.0
    lengths = [len(s) for s in sentences]
    mean_len = statistics.mean(lengths)
    if len(lengths) < 2:
        return mean_len, 0.0, 0.0
    std_dev = statistics.stdev(lengths)
    cv = std_dev / mean_len if mean_len > 0 else 0.0
    return mean_len, std_dev, cv


# ---------------------------------------------------------------------------
# Invisible & Confusable Cleaning
# ---------------------------------------------------------------------------


def detect_invisible_characters(text: str) -> Dict[str, Any]:
    """Find zero-width and invisible characters in text."""
    found: Dict[str, int] = {}
    positions: List[Dict[str, Any]] = []

    for idx, ch in enumerate(text):
        cp = ord(ch)
        if cp in INVISIBLE_CHARS:
            name = INVISIBLE_CHARS[cp]
            found[name] = found.get(name, 0) + 1
            if len(positions) < 5:
                positions.append({"char": f"U+{cp:04X}", "name": name, "index": idx})

    return {
        "count": sum(found.values()),
        "breakdown": found,
        "samples": positions,
    }


def clean_text(text: str) -> str:
    """Scrub invisible characters and normalize nonstandard spaces outside code blocks."""
    # Split out markdown code blocks to preserve verbatim code
    parts = re.split(r"(```[\s\S]*?```|`[^`\n]+`)", text)
    cleaned_parts = []

    for part in parts:
        if part.startswith("`"):
            # Inside code block or inline span: preserve
            cleaned_parts.append(part)
        else:
            # Outside code: remove invisible characters
            filtered = []
            for ch in part:
                cp = ord(ch)
                if cp in INVISIBLE_CHARS:
                    continue
                if cp == 0x00A0:  # NBSP -> normal space
                    filtered.append(" ")
                elif cp == 0x3000:  # Ideographic space -> keep or normalize if trailing
                    filtered.append(ch)
                else:
                    filtered.append(ch)
            s = "".join(filtered)
            # Normalize trailing whitespace on lines
            s = re.sub(r"[ \t]+$", "", s, flags=re.MULTILINE)
            cleaned_parts.append(s)

    return "".join(cleaned_parts)


# ---------------------------------------------------------------------------
# Scoring Algorithm
# ---------------------------------------------------------------------------


def score_text(hits: Dict[str, Any], cv: float, sent_count: int, tokens: int, invisibles: int) -> Tuple[int, str]:
    """Calculate 0-100 ai_tell_score based on pattern diversity, density, and rhythm."""
    if tokens < 10:
        return 0, "clean"

    # Base load from hits
    diversity_score = 0.0
    density_score = 0.0
    families_hit = set()
    decisive_p0_hits = 0

    for pat_id, info in hits.items():
        count = info["count"]
        weight = info["weight"]
        severity = info["severity"]
        family = info["family"]

        families_hit.add(family)
        if severity == "P0":
            decisive_p0_hits += 1
            diversity_score += 15.0
        elif severity == "P1":
            diversity_score += 8.0
        else:
            diversity_score += 3.0

        density_score += min(count, 5) * weight

    # Normalize density against word/char count
    density_norm = min(15.0, (density_score / max(tokens, 100)) * 100.0)

    # Rhythm monotony penalty: if sentence count >= 5 and CV < 0.35, sentences are robotically uniform
    rhythm_penalty = 0.0
    if sent_count >= 5:
        if cv < 0.25:
            rhythm_penalty = 12.0
        elif cv < 0.35:
            rhythm_penalty = 6.0

    # Invisible character penalty: presence of ZWSP/BOM strongly indicates LLM copy-paste
    invis_penalty = min(15.0, invisibles * 5.0)

    raw_score = diversity_score + density_norm + rhythm_penalty + invis_penalty

    # Escalation floors:
    # If 2+ distinct P0 decisive indicators fired, floor is at least 65
    if decisive_p0_hits >= 2:
        raw_score = max(raw_score, 65.0)
    elif decisive_p0_hits == 1 and len(hits) >= 2:
        raw_score = max(raw_score, 45.0)

    final_score = int(round(min(100.0, max(0.0, raw_score))))

    # Map to bands
    if final_score <= 20:
        band = "clean"
    elif final_score <= 40:
        band = "light tells"
    elif final_score <= 65:
        band = "mixed"
    elif final_score <= 85:
        band = "heavy tells"
    else:
        band = "pervasive tells"

    return final_score, band


# ---------------------------------------------------------------------------
# Main Scan Pipeline
# ---------------------------------------------------------------------------


def scan_prose(text: str) -> Dict[str, Any]:
    """Execute scan across all patterns and metrics."""
    tokens, cjk_count = count_words_and_chars(text)
    sentences = split_sentences(text)
    mean_len, std_dev, cv = calculate_length_cv(sentences)
    invis = detect_invisible_characters(text)

    hits: Dict[str, Any] = {}

    for pat in PATTERNS:
        matches = pat["regex"].findall(text)
        if matches:
            # Flatten tuples if groups exist
            flat_matches = []
            for m in matches:
                if isinstance(m, tuple):
                    flat_matches.extend([x for x in m if x])
                else:
                    flat_matches.append(m)

            if flat_matches:
                # Keep unique samples up to 3
                unique_samples = list(dict.fromkeys(flat_matches))[:3]
                hits[pat["id"]] = {
                    "label": pat["label"],
                    "family": pat["family"],
                    "severity": pat["severity"],
                    "weight": pat["weight"],
                    "count": len(flat_matches),
                    "samples": unique_samples,
                    "advice": pat["advice"],
                }

    score, band = score_text(hits, cv, len(sentences), tokens, invis["count"])

    return {
        "_metrics": {
            "token_count": tokens,
            "cjk_char_count": cjk_count,
            "sentence_count": len(sentences),
            "sentence_length_mean": round(mean_len, 1),
            "sentence_length_cv": round(cv, 3),
            "rhythm_monotony": cv < 0.35 if len(sentences) >= 5 else False,
            "invisible_char_count": invis["count"],
            "ai_tell_score": score,
            "ai_tell_band": band,
        },
        "invisible_characters": invis,
        "hits": hits,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic scan and cleaner for AI-writing tells."
    )
    parser.add_argument("path", nargs="?", help="File to scan or clean (reads stdin if omitted)")
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Emit cleaned text with zero-width and stray chars scrubbed.",
    )
    args = parser.parse_args()

    # Read input
    if args.path:
        if not os.path.isfile(args.path):
            sys.stderr.write(f"Error: file not found: {args.path}\n")
            return 1
        with open(args.path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    else:
        content = sys.stdin.read()

    if args.clean:
        cleaned = clean_text(content)
        sys.stdout.write(cleaned)
        return 0

    report = scan_prose(content)
    sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
