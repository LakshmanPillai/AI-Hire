def local_feedback(matched_skills, missing_skills, breakdown, **kwargs):
    tips = []
    if missing_skills:
        tips.append(
            "If you have used "
            + ", ".join(missing_skills[:3])
            + ", name the project and describe what you built."
        )
    if breakdown["projects"] < 15:
        tips.append(
            "Show a project outcome with a concrete number, test result or before-and-after comparison."
        )
    if breakdown["experience"] < 10:
        tips.append(
            "Include internships or relevant volunteer work. State your own contribution."
        )
    return {
        "tips": tips
        or ["Check dates and links and keep your strongest evidence near the top."]
    }


def action_plan(text, role, result, job):
    import re
    from .skills import ROLE_SKILLS
    from .match_utils import extract_skills

    weights = ROLE_SKILLS[role]
    missing = sorted(result["missing_keywords"], key=lambda x: -weights.get(x, 2))
    matched = sorted(result["matched_skills"], key=lambda x: -weights.get(x, 2))
    found = extract_skills(text)
    checks = {
        "Contact": r"\S+@\S+",
        "Education": r"\b(education|bachelor|degree|university|college|b\.?tech|b\.e\.)",
        "Technical skills": r"\b(skills|technologies|tech stack|toolkit)\b",
        "Projects": r"\bprojects?\b",
        "Experience": r"\b(experience|employment|internships?|intern|freelance|volunteer)\b",
        "Measurable results": r"\d+(?:\.\d+)?\s*(?:%|ms\b|seconds?\b|users?\b|requests?\b|tests?\b|records?\b|hours?\b)",
    }
    absent = [k for k, v in checks.items() if not re.search(v, text, re.I)]
    advice = {
        "Contact": "Add a professional email and a working portfolio or GitHub link near your name.",
        "Education": "Include your degree, college and expected graduation year.",
        "Technical skills": "Group tools you actually use under Languages, Frameworks and Databases.",
        "Projects": "Describe one relevant project with the problem, your contribution and a demo or repository link.",
        "Experience": "If you have internship or volunteer work, add the role, dates and contribution. Otherwise lead with projects.",
        "Measurable results": "Add a verified result to a project bullet, such as tests passed, records processed or time saved.",
    }
    tips = []
    if matched:
        tips.append(
            "Show how you used "
            + ", ".join(matched[:3])
            + " in a specific project, beyond listing the names."
        )
    if missing:
        tips.append(
            "Check "
            + ", ".join(missing[:4])
            + " first. If you have used them, name the task and result. Otherwise practise them before adding them."
        )
    tips.extend(advice[k] for k in absent)
    if not tips:
        tips.append("Move your most relevant project to the top and verify your links.")
    example = (matched or found or ["[technology]"])[0]
    return dict(
        missing=missing,
        matched=matched,
        found=found,
        absent=absent,
        tips=tips,
        template=f"Built [feature] with {example} to solve [problem]. Verified [result] using [test or measurement].",
        role=role,
        role_gaps=[k for k in weights if k not in found and k not in missing],
        basis="job" if job and not result.get("role_fallback") else "role",
    )
