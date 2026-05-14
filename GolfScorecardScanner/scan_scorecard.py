#!/usr/bin/env python3
"""
Golf scorecard parser — test the same Claude vision logic used by the iOS app.

Usage:
    python3 scan_scorecard.py <image_path> [--key sk-ant-...]
    ANTHROPIC_API_KEY=sk-ant-... python3 scan_scorecard.py scorecard.jpg
"""

import argparse
import base64
import json
import os
import sys
import anthropic

PROMPT = """
Analyze this golf scorecard image and extract all score data.
Return ONLY a valid JSON object with this exact structure (no other text):
{
  "courseName": "string or null",
  "date": "string or null",
  "players": [
    {
      "playerName": "string or null",
      "holes": [
        { "holeNumber": 1, "par": 4, "score": 5, "handicap": 10 }
      ]
    }
  ],
  "courseInfo": { "rating": 72.1, "slope": 130 }
}
Rules:
- Include all holes visible (1-18 or 1-9 for 9-hole course)
- Use null for unreadable values
- holeNumber must be the actual hole number (1-18)
- Include all players visible on the card
"""


def score_label(diff: int) -> str:
    if diff == 0:
        return "Even par"
    if diff < 0:
        return f"{abs(diff)} under par"
    return f"{diff} over par"


def print_scorecard(data: dict) -> None:
    print()
    if data.get("courseName"):
        print(f"  Course : {data['courseName']}")
    if data.get("date"):
        print(f"  Date   : {data['date']}")
    if info := data.get("courseInfo"):
        parts = []
        if info.get("rating"):
            parts.append(f"Rating {info['rating']}")
        if info.get("slope"):
            parts.append(f"Slope {info['slope']}")
        if parts:
            print(f"  Course : {' | '.join(parts)}")

    for player in data.get("players", []):
        name = player.get("playerName") or "Player"
        holes = sorted(player["holes"], key=lambda h: h["holeNumber"])
        front = [h for h in holes if h["holeNumber"] <= 9]
        back  = [h for h in holes if h["holeNumber"] >= 10]

        print(f"\n  {'-'*60}")
        print(f"  {name}")
        print(f"  {'-'*60}")

        for group_name, group in [("Front Nine", front), ("Back Nine", back)]:
            if not group:
                continue
            nums   = " ".join(f"{h['holeNumber']:>3}" for h in group)
            pars   = " ".join(f"{h['par'] if h['par'] is not None else '-':>3}" for h in group)
            scores = " ".join(f"{h['score'] if h['score'] is not None else '-':>3}" for h in group)
            print(f"\n  {group_name}")
            print(f"  Hole  : {nums}")
            print(f"  Par   : {pars}")
            print(f"  Score : {scores}")

        total_score = sum(h["score"] for h in holes if h["score"] is not None)
        total_par   = sum(h["par"]   for h in holes if h["par"]   is not None)
        front_score = sum(h["score"] for h in front if h["score"] is not None)
        back_score  = sum(h["score"] for h in back  if h["score"] is not None)

        print(f"\n  Front 9 : {front_score}   Back 9 : {back_score}   Total : {total_score}", end="")
        if total_par:
            print(f"  ({score_label(total_score - total_par)})", end="")
        print()

    print()


def main():
    parser = argparse.ArgumentParser(description="Parse a golf scorecard with Claude vision")
    parser.add_argument("image", help="Path to scorecard image (JPEG, PNG, WEBP, GIF)")
    parser.add_argument("--key", help="Anthropic API key (or set ANTHROPIC_API_KEY)")
    parser.add_argument("--json", action="store_true", help="Print raw JSON only")
    args = parser.parse_args()

    api_key = args.key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        sys.exit("Error: provide --key or set ANTHROPIC_API_KEY environment variable")

    path = args.image
    if not os.path.exists(path):
        sys.exit(f"Error: file not found: {path}")

    ext = path.rsplit(".", 1)[-1].lower()
    media_map = {"jpg": "image/jpeg", "jpeg": "image/jpeg",
                 "png": "image/png", "webp": "image/webp", "gif": "image/gif"}
    media_type = media_map.get(ext, "image/jpeg")

    with open(path, "rb") as f:
        image_data = base64.standard_b64encode(f.read()).decode("utf-8")

    print(f"Sending {path} to Claude claude-sonnet-4-6…")

    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": media_type, "data": image_data},
                },
                {"type": "text", "text": PROMPT},
            ],
        }],
    )

    raw = message.content[0].text.strip()
    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        print("Claude returned non-JSON output:")
        print(raw)
        sys.exit(f"JSON parse error: {e}")

    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print_scorecard(data)
        print("--- Raw JSON ---")
        print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
