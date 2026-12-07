import json
from datetime import datetime
from 설정 import DIFFICULTY_ORDER, HIGHSCORE_FILE

MAX_ENTRIES_PER_DIFF = 5


def _default_data():
    return {
        diff: {
            "best_score": 0,
            "best_stage": 1,
            "records": [],
        }
        for diff in DIFFICULTY_ORDER
    }


def load_solo_scoreboard(path=HIGHSCORE_FILE):
    data = _default_data()
    try:
        if path.exists():
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for diff in DIFFICULTY_ORDER:
                    section = raw.get(diff)
                    if isinstance(section, dict):
                        recs = section.get("records", [])
                        clean_recs = []
                        if isinstance(recs, list):
                            for item in recs:
                                if isinstance(item, dict):
                                    clean_recs.append({
                                        "score": int(item.get("score", 0)),
                                        "stage": max(1, int(item.get("stage", 1))),
                                        "lines": max(0, int(item.get("lines", 0))),
                                        "date": str(item.get("date", "")),
                                    })
                        clean_recs.sort(key=lambda r: (-r["score"], -r["stage"], -r["lines"]))
                        clean_recs = clean_recs[:MAX_ENTRIES_PER_DIFF]
                        best_score = max([int(section.get("best_score", 0))] + [r["score"] for r in clean_recs])
                        best_stage = max([1, int(section.get("best_stage", 1))] + [r["stage"] for r in clean_recs])
                        data[diff] = {
                            "best_score": best_score,
                            "best_stage": best_stage,
                            "records": clean_recs,
                        }
    except Exception:
        return _default_data()
    return data


def save_solo_scoreboard(data, path=HIGHSCORE_FILE):
    try:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def record_solo_run(difficulty, score, stage, lines_cleared=0, path=HIGHSCORE_FILE):
    diff = difficulty if difficulty in DIFFICULTY_ORDER else "NORMAL"
    data = load_solo_scoreboard(path)
    section = data[diff]

    prev_best_score = int(section.get("best_score", 0))
    prev_best_stage = int(section.get("best_stage", 1))

    clean_score = max(0, int(score))
    clean_stage = max(1, int(stage))
    clean_lines = max(0, int(lines_cleared))

    is_new_best_score = clean_score > prev_best_score and clean_score > 0
    is_new_best_stage = clean_stage > prev_best_stage and clean_score > 0

    if clean_score > 0 or clean_stage > 1:
        entry = {
            "score": clean_score,
            "stage": clean_stage,
            "lines": clean_lines,
            "date": datetime.now().strftime("%m/%d %H:%M"),
        }
        records = list(section.get("records", []))
        records.append(entry)
        records.sort(key=lambda r: (-r["score"], -r["stage"], -r["lines"]))
        section["records"] = records[:MAX_ENTRIES_PER_DIFF]

    section["best_score"] = max(prev_best_score, clean_score)
    section["best_stage"] = max(prev_best_stage, clean_stage)
    save_solo_scoreboard(data, path)

    return data, {
        "difficulty": diff,
        "score": clean_score,
        "stage": clean_stage,
        "lines": clean_lines,
        "new_best_score": is_new_best_score,
        "new_best_stage": is_new_best_stage,
    }
