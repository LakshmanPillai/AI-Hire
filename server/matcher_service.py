from .skills import ROLE_SKILLS
from .feedback import local_feedback
from .match_utils import (
    education_score,
    experience_score,
    extract_skills,
    keyword_match_score,
    project_score,
    responsibility_score,
    weighted_skill_match,
)


def match_resume(
    resume_text: str,
    job_description: str,
    role="Software Engineer",
):
    """
    Professional Resume vs Job Description Matching.
    Optimized for students, freshers and early-career professionals.
    """

    resume_lower = resume_text.lower()
    jd_lower = job_description.lower()

    # -------------------------------------
    # Skills (35 Marks)
    # -------------------------------------

    resume_skills = extract_skills(
        resume_lower,
    )

    jd_skills = extract_skills(
        jd_lower,
    )

    fallback = not jd_skills
    if fallback:
        jd_skills = list(ROLE_SKILLS[role])
    (
        skill_match,
        matched_skills,
        missing_skills,
    ) = weighted_skill_match(
        resume_skills,
        jd_skills,
    )

    extra_skills = sorted(list(set(resume_skills) - set(jd_skills)))

    skills_score = round(skill_match * 35 / 100)

    # -------------------------------------
    # Education (15 Marks)
    # -------------------------------------

    education = education_score(
        resume_lower,
        jd_lower,
    )

    # -------------------------------------
    # Experience (15 Marks)
    # -------------------------------------

    experience = experience_score(
        resume_lower,
        jd_lower,
    )

    # -------------------------------------
    # Projects (15 Marks)
    # -------------------------------------

    projects = project_score(
        resume_lower,
    )

    # -------------------------------------
    # Responsibilities (10 Marks)
    # -------------------------------------

    responsibilities = responsibility_score(
        resume_text,
        job_description,
    )

    # -------------------------------------
    # Keyword Coverage (10 Marks)
    # -------------------------------------

    keyword_score = keyword_match_score(
        resume_text,
        job_description,
    )

    # -------------------------------------
    # Overall Score
    # -------------------------------------

    overall_match = (
        skills_score
        + education
        + experience
        + projects
        + responsibilities
        + keyword_score
    )

    overall_match = min(
        round(overall_match),
        100,
    )

    # -------------------------------------
    # Local feedback
    # -------------------------------------

    feedback = local_feedback(
        resume_text=resume_text,
        target_role="Resume vs Job Description",
        ats_score=overall_match,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        breakdown={
            "skills": skills_score,
            "projects": projects,
            "experience": experience,
            "sections": 0,
            "formatting": 0,
            "contact": 0,
        },
        job_description=job_description,
    )

    # -------------------------------------
    # Response
    # -------------------------------------

    return {
        "overall_match": overall_match,
        "role_fallback": fallback,
        "skill_match": skill_match,
        "matched_skills": sorted(matched_skills),
        "missing_keywords": sorted(missing_skills),
        "extra_skills": sorted(extra_skills),
        "breakdown": {
            "skills": skills_score,
            "education": education,
            "experience": experience,
            "projects": projects,
            "responsibilities": responsibilities,
            "keywords": keyword_score,
        },
        **feedback,
    }
