import random
import re

from .skills import ROLE_SKILLS


def bank(role, level, mode, n, skills):
    topics = list(dict.fromkeys(skills + list(ROLE_SKILLS.get(role, {}))))
    random.shuffle(topics)
    tech = [
        "Explain a core concept in {} with an example.",
        "How would you test a change involving {}?",
        "Describe a bug you could encounter with {}. How would you isolate it?",
        "What alternative to {} would you consider and why?",
        "Walk me through a project where {} would be useful.",
        "How would you measure performance when using {}?",
        "What common mistake do beginners make with {}?",
        "How would you handle unexpected input in a project using {}?",
        "Explain a design trade-off involving {}.",
        "What would you document for someone taking over your work with {}?",
    ]
    hr = [
        "Why are you pursuing a role as a " + role + "?",
        "Describe a time you changed your mind after feedback.",
        "When did you have to learn something quickly?",
        "How have you resolved a disagreement with a teammate?",
        "Tell me about a missed deadline and what changed afterwards.",
        "Describe a project you are proud of and your contribution.",
        "How do you prioritise two urgent assignments?",
        "When have you explained technical work to a non-technical audience?",
        "Describe a mistake you took responsibility for.",
        "What would you like to learn in your first three months?",
    ]
    random.shuffle(tech)
    random.shuffle(hr)
    extra = {
        "Hard": " Include constraints, alternatives and measurable outcomes.",
        "Easy": " Keep it simple.",
    }.get(level, "")
    return [
        (
            hr[i]
            if mode == "HR" or (mode == "Mixed" and i % 2)
            else tech[i].format(topics[i % len(topics)])
        )
        + extra
        for i in range(n)
    ]


def local(answers):
    feedback = []
    for a in answers:
        hints = []
        if len(a.split()) < 25:
            hints.append("Expand your reasoning with a concrete example.")
        if not re.search(r"\b(i|my|we)\b", a, re.IGNORECASE):
            hints.append("Clarify your own contribution where relevant.")
        if not re.search(r"\d|result|outcome|because|therefore", a, re.IGNORECASE):
            hints.append("Explain why it worked or describe the outcome.")
        feedback.append(
            f"{len(a.split())} words. "
            + (" ".join(hints) or "Try a shorter version and compare the key points.")
        )
    return dict(
        source="local",
        overallScore=None,
        summary="Local practice review uses word counts and writing cues. Technical accuracy has not been assessed.",
        strengths=[f"Completed {len(answers)} answers."],
        improvements=[
            "Compare each answer with your notes and verify technical claims."
        ],
        feedback=feedback,
    )
