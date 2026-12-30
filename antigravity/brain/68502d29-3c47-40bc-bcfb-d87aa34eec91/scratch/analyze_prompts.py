#!/usr/bin/env python3
"""Quantitative and qualitative analysis of extracted user prompts."""
import json
import re
import statistics
from collections import Counter, defaultdict

DATA_PATH = "/home/winrain/.gemini/antigravity/brain/68502d29-3c47-40bc-bcfb-d87aa34eec91/scratch/user_prompts.json"

with open(DATA_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

convs = data["conversations"]
all_prompts = []
first_prompts = []
followup_prompts = []

for c in convs:
    for p in c["prompts"]:
        rec = dict(p)
        rec["conv_id"] = c["conversation_id"]
        rec["title"] = c["title"]
        rec["project_id"] = c["project_id"]
        rec["conv_create"] = c["create_time"]
        rec["conv_turns"] = c["prompt_count"]
        all_prompts.append(rec)
        if p["turn_index"] == 0:
            first_prompts.append(rec)
        else:
            followup_prompts.append(rec)

def stats(arr):
    if not arr:
        return {}
    s = sorted(arr)
    n = len(s)
    return {
        "n": n,
        "min": s[0],
        "p25": s[n // 4],
        "median": statistics.median(s),
        "mean": round(statistics.mean(s), 1),
        "p75": s[(3 * n) // 4],
        "p90": s[int(n * 0.9)],
        "max": s[-1],
    }

print("=== OVERALL METRICS ===")
dates = [c["create_time"][:10] for c in convs if c["create_time"]]
print(f"Date range: {min(dates)} ~ {max(dates)}")
print(f"Conversations: {len(convs)}, Total prompts: {len(all_prompts)} (First: {len(first_prompts)}, Follow-up: {len(followup_prompts)})")
turns_per_conv = [c["prompt_count"] for c in convs]
print("Turns/conv:", stats(turns_per_conv))
print("All prompt char_len:", stats([p["char_len"] for p in all_prompts]))
print("First prompt char_len:", stats([p["char_len"] for p in first_prompts]))
print("Follow-up prompt char_len:", stats([p["char_len"] for p in followup_prompts]))

# Length buckets
def bucket(l):
    if l < 30: return "1. <30자 (초단문)"
    if l < 100: return "2. 30~99자 (단문)"
    if l < 300: return "3. 100~299자 (중문)"
    if l < 1000: return "4. 300~999자 (장문)"
    return "5. 1000자+ (초장문/명세)"

print("\n=== LENGTH BUCKETS (ALL / FIRST / FOLLOWUP) ===")
for name, group in [("ALL", all_prompts), ("FIRST", first_prompts), ("FOLLOWUP", followup_prompts)]:
    c = Counter(bucket(p["char_len"]) for p in group)
    print(f"[{name}]", dict(sorted(c.items())))

# Conversation depth buckets
def depth_bucket(t):
    if t == 1: return "1턴 (단발)"
    if t <= 5: return "2~5턴 (단기)"
    if t <= 15: return "6~15턴 (중기)"
    if t <= 30: return "16~30턴 (장기)"
    return "31턴+ (초장기)"

print("\n=== CONVERSATION DEPTH ===")
print(dict(sorted(Counter(depth_bucket(c["prompt_count"]) for c in convs).items())))

print("\n=== TOP 10 DEEPEST CONVERSATIONS ===")
for c in sorted(convs, key=lambda x: x["prompt_count"], reverse=True)[:10]:
    print(f"  {c['prompt_count']:3d} turns | {c['create_time'][:10]} | {c['conversation_id'][:8]} | {c['title']}")

# Feature detection across prompts
patterns = {
    "markdown_headers": re.compile(r"(?m)^#{1,4}\s+"),
    "bullet_or_numbered": re.compile(r"(?m)^\s*(?:[-*•]|\d+[.)])\s+"),
    "code_block": re.compile(r"```"),
    "file_path_or_ext": re.compile(r"[\w\-/]+\.(?:py|md|docx|pdf|json|csv|xlsx|txt|yaml|yml|html|js|ts|png|jpg|sh)\b", re.I),
    "role_persona": re.compile(r"리뷰어|입장에서|역할|Role|비전공자|전문가|교수님|독자"),
    "plan_first": re.compile(r"먼저|우선|정리부터|설계\s*부터|계획|분석해줘|분석하고|검토해|어떻게\s*(?:수정|개선|진행|할지)"),
    "negative_constraint": re.compile(r"제외|하지\s*마|말고|없이|건드리지|수정하지|빼고|만\s*(?:수정|도출|적용|사용|추출|분석)"),
    "output_format": re.compile(r"표로|마크다운|markdown|csv|excel|xlsx|ppt|png|그래프|차트|보고서|요약|정리해줘|리스트|목록|json"),
    "question_or_ask": re.compile(r"\?|알려줘|있어\?|어때|어떻게\s*생각|가능할까|문제없는|원인이|왜\s"),
    "correction_or_pivot": re.compile(r"아니|말고|잘못|다시|그런데|근데|여전히|안되|안나오|깨지|오류|에러|워닝|실패|이상하|다르게"),
    "approval_short": re.compile(r"^(?:응|네|좋아|진행해|진행해줘|그렇게\s*해줘|알겠어|오케이|ok|yes|진행|적용해줘|수정해줘|해줘|좋아요|진행하자)[.!?~\s]*$", re.I),
    "testing_or_verify": re.compile(r"테스트|검증|확인해줘|잘\s*도출|돌려|실행해|pytest|unittest|예외|엣지|edge case"),
    "slash_or_skill": re.compile(r"(?:^|\s)/(?:plan|goal|compact|boost|grill-me|teamwork|learn|schedule|browser)\b"),
    "english_heavy": re.compile(r"[A-Za-z]{4,}"),
    "log_or_traceback": re.compile(r"Traceback|Error:|Warning:|Exception|INFO:|WARNING:|####|File \"", re.I),
    "other_ai_ref": re.compile(r"다른\s*AI|gpt|claude|제미나이|gemini|챗지피티", re.I),
    "context_background": re.compile(r"배경|목적|목표|위해|현재|기존|지금|상황|원하는|하고\s*싶은데"),
    "multi_ask_in_one": re.compile(r"그리고|추가로|또한|뿐만\s*아니라|랑\s|하고\s.*해줘|해주고"),
}

print("\n=== FEATURE RATES (ALL 621 / FIRST 57 / FOLLOWUP) ===")
for name, pat in patterns.items():
    a = sum(1 for p in all_prompts if pat.search(p["text"]))
    fi = sum(1 for p in first_prompts if pat.search(p["text"]))
    fo = sum(1 for p in followup_prompts if pat.search(p["text"]))
    print(f"  {name:22s}: ALL {a:3d}/{len(all_prompts)} ({a/len(all_prompts)*100:4.1f}%) | FIRST {fi:2d}/{len(first_prompts)} ({fi/len(first_prompts)*100:4.1f}%) | FU {fo:3d}/{len(followup_prompts)} ({fo/len(followup_prompts)*100:4.1f}%)")

# Project distribution
print("\n=== PROJECT DISTRIBUTION ===")
proj_counts = Counter(c["project_id"] for c in convs)
for pid, cnt in proj_counts.most_common():
    p_turns = sum(c["prompt_count"] for c in convs if c["project_id"] == pid)
    titles = [c["title"] for c in convs if c["project_id"] == pid][:4]
    print(f"  {pid}: {cnt} convs, {p_turns} prompts | e.g. {titles}")

# Timeline trend (by month / half-month)
print("\n=== TIMELINE TREND ===")
by_period = defaultdict(list)
for c in convs:
    dt = c["create_time"][:10]
    if not dt: continue
    ym = dt[:7]
    half = "H1" if int(dt[8:10]) <= 15 else "H2"
    by_period[f"{ym}-{half}"].append(c)

for period in sorted(by_period):
    cs = by_period[period]
    f_lens = [c["prompts"][0]["char_len"] for c in cs if c["prompts"]]
    turns = [c["prompt_count"] for c in cs]
    print(f"  {period}: {len(cs):2d} convs | avg turns {statistics.mean(turns):4.1f} | first prompt med {statistics.median(f_lens):5.0f} chars, mean {statistics.mean(f_lens):5.0f}")

# Check polite vs casual tone
casual = sum(1 for p in all_prompts if re.search(r"(?:해줘|알려줘|있어\?|야\?|할게|하자|봐줘|줄래\?|생각해|거야|거든|어때|보여줘|만들어줘|찾아줘|고쳐줘)", p["text"]))
formal = sum(1 for p in all_prompts if re.search(r"(?:해주세요|알려주세요|있나요|할게요|부탁드립니다|합니다|입니다|주세요)", p["text"]))
print(f"\nTone indicators: casual(반말)={casual}, formal(존댓말)={formal}")
