from __future__ import annotations

import argparse
import json

from agents.story_agent import generate_story
from agents.trend_agent import analyse_trends


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Phase 2 story intelligence baseline.")
    parser.add_argument("--db", default="data/in_this_town.sqlite3")
    parser.add_argument("--topic", default="a neighbourhood misunderstanding")
    args = parser.parse_args()
    report = analyse_trends(args.db)
    story = generate_story(args.db, args.topic)
    print(json.dumps({"trend_report": report, "story": story}, indent=2))


if __name__ == "__main__":
    main()
