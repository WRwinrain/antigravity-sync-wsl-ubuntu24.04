#!/usr/bin/env python3
"""Extract user prompts from all Antigravity conversation transcripts."""
import glob
import json
import os
import re

BRAIN_DIR = "/home/winrain/.gemini/antigravity/brain"
CURR_CONV = "68502d29-3c47-40bc-bcfb-d87aa34eec91"
CONV_LIST_PATH = f"{BRAIN_DIR}/{CURR_CONV}/.system_generated/steps/9/output.txt"
OUT_PATH = f"{BRAIN_DIR}/{CURR_CONV}/scratch/user_prompts.json"

# Load conversation metadata from ListConversations output
conv_meta = {}
if os.path.exists(CONV_LIST_PATH):
    with open(CONV_LIST_PATH, "r", encoding="utf-8") as f:
        txt = f.read()
    idx = txt.find("{")
    if idx != -1:
        data = json.loads(txt[idx:])
        for c in data.get("conversations", []):
            conv_meta[c["id"]] = {
                "title": c.get("annotations", {}).get("title", ""),
                "createTime": c.get("metadata", {}).get("createTime", ""),
                "updateTime": c.get("state", {}).get("updateTime", ""),
                "projectId": c.get("metadata", {}).get("projectId", ""),
                "summary": c.get("state", {}).get("summary", ""),
            }

def extract_user_text(raw_content: str) -> str:
    if not raw_content:
        return ""
    m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw_content, re.DOTALL)
    if m:
        return m.group(1).strip()
    # Strip metadata / settings blocks if present without USER_REQUEST
    cleaned = re.sub(r"<ADDITIONAL_METADATA>.*?</ADDITIONAL_METADATA>", "", raw_content, flags=re.DOTALL)
    cleaned = re.sub(r"<USER_SETTINGS_CHANGE>.*?</USER_SETTINGS_CHANGE>", "", cleaned, flags=re.DOTALL)
    return cleaned.strip()

results = []
transcript_files = sorted(glob.glob(f"{BRAIN_DIR}/*/.system_generated/logs/transcript.jsonl"))

for tf in transcript_files:
    conv_id = tf.split("/brain/")[1].split("/")[0]
    if conv_id == CURR_CONV:
        continue  # skip current meta-request conversation

    full_tf = tf.replace("transcript.jsonl", "transcript_full.jsonl")
    full_lines = None

    prompts = []
    total_steps = 0
    model_responses = 0
    models_used = set()
    has_artifacts = False

    with open(tf, "r", encoding="utf-8", errors="replace") as f:
        for line_no, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            total_steps += 1
            if obj.get("type") == "PLANNER_RESPONSE":
                model_responses += 1
                if obj.get("model"):
                    models_used.add(obj["model"])
            if obj.get("type") == "USER_INPUT" and obj.get("source") in ("USER_EXPLICIT", "USER", None):
                content = obj.get("content", "")
                if "truncated_fields" in obj and "content" in obj.get("truncated_fields", []) and os.path.exists(full_tf):
                    if full_lines is None:
                        with open(full_tf, "r", encoding="utf-8", errors="replace") as ff:
                            full_lines = ff.readlines()
                    if line_no < len(full_lines):
                        try:
                            full_obj = json.loads(full_lines[line_no])
                            content = full_obj.get("content", content)
                        except json.JSONDecodeError:
                            pass
                text = extract_user_text(content)
                if text:
                    prompts.append({
                        "turn_index": len(prompts),
                        "step_index": obj.get("step_index"),
                        "created_at": obj.get("created_at", ""),
                        "text": text,
                        "char_len": len(text),
                        "line_count": text.count("\n") + 1,
                    })

    # Also check if there are artifacts (md files in brain/conv_id)
    conv_dir = os.path.join(BRAIN_DIR, conv_id)
    md_files = [fn for fn in os.listdir(conv_dir) if fn.endswith(".md")] if os.path.isdir(conv_dir) else []

    meta = conv_meta.get(conv_id, {})
    results.append({
        "conversation_id": conv_id,
        "title": meta.get("title", ""),
        "project_id": meta.get("projectId", ""),
        "create_time": meta.get("createTime", ""),
        "update_time": meta.get("updateTime", ""),
        "prompt_count": len(prompts),
        "total_steps": total_steps,
        "model_responses": model_responses,
        "models_used": sorted(models_used),
        "artifact_count": len(md_files),
        "prompts": prompts,
    })

results.sort(key=lambda x: x.get("create_time", ""), reverse=True)

output = {
    "total_conversations_in_api": len(conv_meta) - 1,
    "transcripts_found": len(results),
    "total_user_prompts": sum(r["prompt_count"] for r in results),
    "conversations": results,
}

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"Extracted {output['total_user_prompts']} prompts across {output['transcripts_found']} conversations (API had {output['total_conversations_in_api']}).")
