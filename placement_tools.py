import json
from pathlib import Path

DATA_PATH = Path(__file__).with_name("placement_data.json")


def _load_data() -> dict:
    with DATA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_placement_rules() -> dict:
    """Returns official campus placement rules and policy notes."""
    data = _load_data()
    return {"rules": data["rules"]}


def check_eligibility(cgpa: float, active_backlogs: int, branch: str) -> dict:
    """Checks whether a student meets general and company-specific eligibility criteria."""
    data = _load_data()
    branch_upper = branch.strip().upper()
    results = []

    for company in data["drives"]:
        eligible = (
            cgpa >= company["min_cgpa"]
            and active_backlogs <= company["max_backlogs"]
            and (not company["branches"] or branch_upper in company["branches"])
        )
        results.append({
            "company": company["company"],
            "role": company["role"],
            "eligible": eligible,
            "min_cgpa": company["min_cgpa"],
            "max_backlogs": company["max_backlogs"],
            "date": company["date"],
        })

    return {"student": {"cgpa": cgpa, "active_backlogs": active_backlogs, "branch": branch_upper}, "drives": results}


def get_drive_schedule(company_name: str = "") -> dict:
    """Returns upcoming placement drive schedules, optionally filtered by company name."""
    data = _load_data()
    query = company_name.strip().lower()
    drives = data["drives"]
    if query:
        drives = [d for d in drives if query in d["company"].lower()]
    return {"drives": drives}


def score_resume_keywords(job_description: str, resumes: list[dict]) -> dict:
    """Computes a simple deterministic keyword overlap score to assist resume ranking.

    Each item in resumes should have 'candidate_name' and 'resume_text'.
    """
    jd_tokens = {w.strip(".,()").lower() for w in job_description.split() if len(w) > 3}
    ranked = []

    for item in resumes:
        name = item.get("candidate_name", "Unknown")
        text = item.get("resume_text", "")
        res_tokens = {w.strip(".,()").lower() for w in text.split() if len(w) > 3}
        matched = sorted(jd_tokens & res_tokens)
        score = round((len(matched) / max(len(jd_tokens), 1)) * 100, 1)
        ranked.append({
            "candidate_name": name,
            "keyword_match_pct": score,
            "matched_keywords": matched[:15],
        })

    ranked.sort(key=lambda x: x["keyword_match_pct"], reverse=True)
    return {"ranked_candidates": ranked}