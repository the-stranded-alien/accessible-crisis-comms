#!/usr/bin/env python3
"""Baseline inference script for the Accessible Crisis Communication Hub.

Uses the OpenAI-compatible API client to run an LLM agent against the
environment and produce structured stdout logs for evaluation.

Required environment variables:
  API_BASE_URL — LLM proxy endpoint injected by validator
  API_KEY      — API key injected by validator
  MODEL_NAME   — model to use (e.g. gpt-4o)
  ENV_URL      — environment URL (defaults to http://localhost:7860)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any, Optional
from urllib import error as urllib_error
from urllib import request as urllib_request

# ── Config ────────────────────────────────────────────────────────────────

API_BASE_URL = os.environ.get("API_BASE_URL", "https://api.openai.com/v1")
MODEL_NAME = os.environ.get("MODEL_NAME", "gpt-4o")
API_KEY = os.environ.get("API_KEY", "")
ENV_URL = os.environ.get("ENV_URL", "http://localhost:7860")
client: Optional[Any] = None
OPENAI_AVAILABLE = False


def _initialize_openai_client() -> tuple[Optional[Any], bool]:
    """Initialize OpenAI client from injected validator env vars only.

    If `openai` package is missing in the runtime, attempt a best-effort
    installation and retry import. This preserves strict API_BASE_URL/API_KEY
    usage while preventing import-time crashes in minimal validator images.
    """
    try:
        from openai import OpenAI  # type: ignore[import-not-found]
    except Exception:
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "openai>=1.0.0", "--quiet"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            from openai import OpenAI  # type: ignore[import-not-found]
        except Exception:
            return None, False

    try:
        c = OpenAI(
            api_key=os.environ["API_KEY"],
            base_url=os.environ["API_BASE_URL"],
        )
        return c, True
    except Exception:
        return None, False


client, OPENAI_AVAILABLE = _initialize_openai_client()

# ── Helpers ───────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """\
You are an emergency communication coordinator AI. Your job is to dispatch
accessible alerts to diverse populations during a crisis. Each population
group has specific accessibility needs:

- deaf_hoh: Deaf/Hard of Hearing — use visual/tactile channels (sms, visual_alarm, vibration, asl_video, digital_signage). NEVER use pa_system alone.
- blind_low_vision: Blind/Low Vision — use audio/screen-reader channels (pa_system, screen_reader_push, sms). NEVER use visual_alarm or digital_signage alone.
- cognitive: Cognitive Disabilities — use simplified_text with simplification_level "simplified" or "very_simplified".
- non_english_es: Spanish speakers — use multilingual channel with language "es".
- non_english_zh: Mandarin speakers — use multilingual channel with language "zh".
- mobility_impaired: Mobility Impaired — alert via standard channels AND dispatch evacuation_team.
- elderly: Elderly — use simplified language, multiple channels for redundancy.
- general: General population — any standard channel works.

Available action_types: send_alert, check_acknowledgments, dispatch_evacuation, update_alert, request_situation_update

Available channels: pa_system, sms, visual_alarm, vibration, screen_reader_push, asl_video, simplified_text, multilingual, digital_signage, evacuation_team

Priority levels: critical, urgent, informational
Simplification levels: standard, simplified, very_simplified

You MUST respond with a single JSON object (no markdown, no extra text):
{
  "action_type": "...",
  "target_group": "...",  // population group id
  "channel": "...",        // channel id
  "content": "...",        // alert message text (be specific and helpful)
  "priority_level": "...",
  "language": "en",        // "en", "es", or "zh"
  "simplification_level": "standard"  // "standard", "simplified", or "very_simplified"
}

Strategy:
1. First, assess the situation with request_situation_update if needed.
2. Send alerts to the most vulnerable groups FIRST (deaf, blind, mobility-impaired, cognitive).
3. Use APPROPRIATE channels for each group — this is critical for scoring.
4. Adapt content: simplify for cognitive/elderly, translate for non-English speakers.
5. Dispatch evacuation teams to mobility-impaired and elderly.
6. Check acknowledgments and follow up on groups that haven't responded.
7. Update alerts when situation changes (new phases, channel outages).
"""


def log(tag: str, **kwargs):
    """Print structured log line."""
    parts = " ".join(f"{k}={v}" for k, v in kwargs.items())
    ts = datetime.now(timezone.utc).isoformat()
    print(f"[{tag}] {parts} timestamp={ts}", flush=True)


def env_post(path: str, payload: dict | None = None) -> dict:
    url = f"{ENV_URL}{path}"
    body = json.dumps(payload or {}).encode("utf-8")
    req = urllib_request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib_request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib_error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"POST {path} failed with {exc.code}: {err_body}") from exc
    except urllib_error.URLError as exc:
        raise RuntimeError(f"POST {path} failed: {exc}") from exc


def env_get(path: str) -> dict:
    url = f"{ENV_URL}{path}"
    req = urllib_request.Request(url, method="GET")
    try:
        with urllib_request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib_error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GET {path} failed with {exc.code}: {err_body}") from exc
    except urllib_error.URLError as exc:
        raise RuntimeError(f"GET {path} failed: {exc}") from exc


def build_user_message(obs: dict) -> str:
    """Build a concise prompt from the observation."""
    parts = [
        f"Emergency: {obs['emergency_type']} | Severity: {obs['severity']} | Location: {obs['location']}",
        f"Situation: {obs['situation_update']}",
        f"Step: {obs['step_count']}/{obs['max_steps']}",
        f"Available channels: {', '.join(obs['available_channels'])}",
        f"Resources: {json.dumps(obs['resources_available'])}",
        "",
        "Affected populations:",
    ]
    for group in obs["affected_populations"]:
        ack_pct = obs["acknowledgments"].get(group["group_id"], 0.0)
        people = group.get("people", [])
        group_location = people[0].get("location", "unknown") if people else "unknown"
        parts.append(
            f"  - {group['group_id']} ({group['count']} people, {group_location}): "
            f"ack={ack_pct:.0%} | needs: {group['needs_description']}"
        )

    if obs["alerts_sent"]:
        parts.append("")
        parts.append("Recent alerts sent:")
        for a in obs["alerts_sent"][-5:]:
            parts.append(f"  step {a['step']}: {a['target_group']} via {a['channel']}")

    parts.append("")
    parts.append(f"Feedback: {obs['message']}")
    parts.append("")
    parts.append("Decide your next action. Respond with a single JSON object.")
    return "\n".join(parts)


def fallback_policy(obs: dict) -> dict:
    """Deterministic policy used when LLM credentials are unavailable."""
    # Priority order for vulnerable populations first.
    priority = [
        "deaf_hoh",
        "blind_low_vision",
        "mobility_impaired",
        "cognitive",
        "non_english_es",
        "non_english_zh",
        "elderly",
        "general",
    ]
    ack = obs.get("acknowledgments", {})
    available = set(obs.get("available_channels", []))

    # First, send alerts to groups with low acknowledgment.
    for group in priority:
        if ack.get(group, 0.0) < 0.7:
            if group == "deaf_hoh":
                channel, lang, simpl = "sms", "en", "standard"
            elif group == "blind_low_vision":
                channel, lang, simpl = "screen_reader_push", "en", "standard"
            elif group == "cognitive":
                channel, lang, simpl = "simplified_text", "en", "very_simplified"
            elif group == "non_english_es":
                channel, lang, simpl = "multilingual", "es", "standard"
            elif group == "non_english_zh":
                channel, lang, simpl = "multilingual", "zh", "standard"
            elif group == "elderly":
                channel, lang, simpl = "simplified_text", "en", "simplified"
            elif group == "mobility_impaired":
                # Ensure dispatch happens at least once.
                if obs.get("resources_available", {}).get("evacuation_teams", 0) > 0:
                    return {
                        "action_type": "dispatch_evacuation",
                        "target_group": "mobility_impaired",
                        "priority_level": "critical",
                    }
                channel, lang, simpl = "sms", "en", "standard"
            else:
                channel, lang, simpl = "sms", "en", "standard"

            if channel not in available:
                channel = "sms" if "sms" in available else list(available)[0]

            return {
                "action_type": "send_alert",
                "target_group": group,
                "channel": channel,
                "content": "Emergency alert: follow official instructions immediately and stay calm.",
                "priority_level": "critical",
                "language": lang,
                "simplification_level": simpl,
            }

    # If everyone has high acknowledgment, re-check status.
    return {
        "action_type": "check_acknowledgments",
        "priority_level": "urgent",
    }


def ask_llm(obs: dict) -> dict:
    """Query the LLM for the next action."""
    if not OPENAI_AVAILABLE or client is None:
        # Keep script runnable if the runtime cannot provide openai package.
        # The policy still operates, but validator should normally have proxy
        # calls through OpenAI client once package install succeeds.
        return fallback_policy(obs)

    user_msg = build_user_message(obs)
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.3,
            max_tokens=300,
        )
        raw = response.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
            if raw.endswith("```"):
                raw = raw[:-3]
            raw = raw.strip()
        return json.loads(raw)
    except Exception as exc:
        print(f"LLM proxy call failed using API_BASE_URL/API_KEY: {exc}", file=sys.stderr)
        return fallback_policy(obs)


# ── Main loop ─────────────────────────────────────────────────────────────

def run_task(task_id: str) -> dict:
    """Run a single task end-to-end. Returns grade dict."""
    log("START", task_id=task_id)
    total_reward = 0.0
    step_num = 0
    score = 0.0
    grade: dict = {}

    try:
        obs = env_post("/reset", {"task_id": task_id})
    except Exception as exc:
        print(f"Reset failed for {task_id}: {exc}", file=sys.stderr)
        log(
            "END",
            task_id=task_id,
            score=f"{score:.4f}",
            steps=step_num,
            cumulative_reward=f"{total_reward:.4f}",
        )
        return grade

    done = bool(obs.get("done", False))
    max_steps = int(obs.get("max_steps", 60))

    for current_step in range(1, max_steps + 1):
        if done:
            break

        step_num = current_step
        action = ask_llm(obs)

        try:
            obs = env_post("/step", action)
            reward = float(obs.get("reward", 0.0) or 0.0)
            done = bool(obs.get("done", False))
        except Exception as exc:
            # Keep the episode alive and log the failed turn.
            print(f"Step failed for {task_id} at step {current_step}: {exc}", file=sys.stderr)
            reward = 0.0
            done = False

        total_reward += reward

        log(
            "STEP",
            step=step_num,
            action=action.get("action_type", "?"),
            target=action.get("target_group", ""),
            channel=action.get("channel", ""),
            reward=f"{reward:.4f}",
            cumulative=f"{total_reward:.4f}",
            done=done,
        )

    grade = obs.get("metadata", {}).get("grade", {}) if isinstance(obs, dict) else {}
    score = float(grade.get("total", 0.0) or 0.0)
    log(
        "END",
        task_id=task_id,
        score=f"{score:.4f}",
        steps=step_num,
        cumulative_reward=f"{total_reward:.4f}",
    )
    return grade


def main():
    print("=" * 60)
    print("Accessible Crisis Communication Hub — Baseline Inference")
    print("=" * 60)
    print(f"ENV_URL:      {ENV_URL}")
    print(f"MODEL:        {MODEL_NAME}")
    print(f"API_BASE_URL: {API_BASE_URL}")
    print()

    # Strict validator contract: must use injected proxy credentials.
    if "API_BASE_URL" not in os.environ or "API_KEY" not in os.environ:
        print("Missing required environment variables: API_BASE_URL and API_KEY")
        sys.exit(1)

    # Verify connectivity
    try:
        health = env_get("/health")
        print(f"Health check: {health['status']}")
    except Exception as exc:
        print(f"Cannot reach environment at {ENV_URL}: {exc}")
        sys.exit(1)

    # Get available tasks
    tasks_resp = env_get("/tasks")
    task_ids = [t["task_id"] for t in tasks_resp["tasks"]]
    print(f"Available tasks: {task_ids}")
    print()

    results = {}
    for tid in task_ids:
        print(f"\n{'─' * 40}")
        print(f"Running task: {tid}")
        print(f"{'─' * 40}")
        grade = run_task(tid)
        results[tid] = grade
        print(f"Grade: {json.dumps(grade, indent=2)}")

    # Summary
    print(f"\n{'=' * 60}")
    print("RESULTS SUMMARY")
    print(f"{'=' * 60}")
    for tid, grade in results.items():
        print(f"  {tid}: {grade.get('total', 0.0):.4f}")
    avg = sum(g.get("total", 0.0) for g in results.values()) / max(len(results), 1)
    print(f"\n  Average score: {avg:.4f}")

    # Save results
    output = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL_NAME,
        "results": results,
        "average_score": round(avg, 4),
    }
    with open("inference_results.json", "w") as f:
        json.dump(output, f, indent=2)
    print("\nResults saved to inference_results.json")


if __name__ == "__main__":
    main()
