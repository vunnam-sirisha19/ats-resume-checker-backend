import re
from sentence_transformers import SentenceTransformer, util

from .skills_db import TECH_SKILLS

# Loaded once when the server starts, reused for every request
_model = SentenceTransformer('all-MiniLM-L6-v2')


def clean_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\+\#\.\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_skills_found(text: str) -> set:
    cleaned = clean_text(text)
    found = set()
    for skill in TECH_SKILLS:
        skill_clean = clean_text(skill)
        pattern = r"(?<![a-z0-9])" + re.escape(skill_clean) + r"(?![a-z0-9])"
        if re.search(pattern, cleaned):
            found.add(skill)
    return found
def check_formatting_issues(resume_text: str) -> dict:
    """
    Flags common ATS-unfriendly patterns detectable from parsed text.
    Since ATS systems parse resumes as plain text, layout issues often
    show up as garbled or missing content here.
    """
    issues = []

    # Very short extracted text usually means content was in images/graphics
    word_count = len(resume_text.split())
    if word_count < 150:
        issues.append(
            "Resume text seems very short after parsing — this can happen "
            "if content is inside images, icons, or graphics that ATS systems can't read."
        )

    # Check for standard section headers
    lower_text = resume_text.lower()
    expected_sections = ["experience", "education", "skills"]
    missing_sections = [s for s in expected_sections if s not in lower_text]
    if missing_sections:
        issues.append(
            f"Couldn't detect standard section(s): {', '.join(missing_sections)}. "
            "Use clear headers like 'Experience', 'Education', 'Skills' so ATS "
            "systems can categorize your content correctly."
        )

    # Detect excessive special characters (common when tables/columns get mis-parsed)
    special_char_ratio = len(re.findall(r"[|_~^`]", resume_text)) / max(word_count, 1)
    if special_char_ratio > 0.05:
        issues.append(
            "Detected unusual characters in the parsed text, which often means "
            "your resume uses tables or multi-column layouts. ATS systems parse "
            "these poorly — a single-column layout is safer."
        )

    # Check for contact info presence (email pattern)
    if not re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", resume_text):
        issues.append(
            "No email address detected in the parsed text. Make sure your "
            "contact info isn't inside an image or header/footer, since some "
            "ATS parsers skip those."
        )

    return {
        "is_ats_friendly": len(issues) == 0,
        "issues": issues,
    }


def semantic_similarity(resume_text: str, jd_text: str) -> float:
    """
    Uses a pretrained sentence-embedding neural network (MiniLM) to
    measure semantic similarity between resume and JD — this understands
    meaning, not just exact word overlap. E.g. 'built REST APIs' and
    'developed backend services' will score as similar even though they
    share no keywords.
    """
    embeddings = _model.encode([resume_text, jd_text], convert_to_tensor=True)
    similarity = util.cos_sim(embeddings[0], embeddings[1]).item()
    return round(similarity * 100, 2)


def score_resume(resume_text: str, jd_text: str) -> dict:
    resume_skills = extract_skills_found(resume_text)
    jd_skills = extract_skills_found(jd_text)

    matched_skills = sorted(resume_skills & jd_skills)
    missing_skills = sorted(jd_skills - resume_skills)

    skill_score = (
        round(len(matched_skills) / len(jd_skills) * 100, 2) if jd_skills else 0.0
    )

    text_similarity_score = semantic_similarity(resume_text, jd_text)

    final_score = round(skill_score * 0.7 + text_similarity_score * 0.3, 2)

    formatting_check = check_formatting_issues(resume_text)

    return {
        "final_score": final_score,
        "skill_match_score": skill_score,
        "text_similarity_score": text_similarity_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "total_jd_skills_detected": len(jd_skills),
        "formatting_check": formatting_check,
    }