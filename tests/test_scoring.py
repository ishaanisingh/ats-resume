from backend.services.ats_scorer import calculate_overall_score, validate_skills_with_projects
from backend.utils.file_utils import get_default_grammar_results, get_default_location_results

STRONG_RESUME = {
    "professional_summary": "Backend developer who builds and deploys Python web services.",
    "experience": [{"job_title": "Intern", "description": "Built REST APIs used by 500 users."}],
    "education": [{"degree": "B.Tech", "institution": "Example Institute of Technology"}],
    "projects": [{"title": "Job Queue", "description": "Python and Docker"}],
    "skills": ["Python", "Docker", "FastAPI"],
}
SKILLS = STRONG_RESUME["skills"]
NO_VALIDATION = {"validation_score": 0.0, "validation_percentage": 0.0}


def score(resume, skills, jd_keywords=None):
    return calculate_overall_score(
        text="- Built REST APIs used by 500 users\n- Improved speed by 30%",
        parsed_resume=resume,
        skills=skills,
        keywords=skills,
        action_verbs=["built", "improved"],
        skill_validation_results=NO_VALIDATION,
        grammar_results=get_default_grammar_results(),
        location_results=get_default_location_results(),
        jd_keywords=jd_keywords,
    )


def test_score_stays_between_0_and_100():
    for resume, skills in [({}, []), (STRONG_RESUME, SKILLS)]:
        assert 0 <= score(resume, skills)["overall_score"] <= 100


def test_complete_resume_beats_empty_resume():
    assert score(STRONG_RESUME, SKILLS)["overall_score"] > score({}, [])["overall_score"]


def test_missing_job_keywords_are_penalised():
    result = score(STRONG_RESUME, SKILLS, jd_keywords=["Kubernetes", "Rust", "Terraform", "Kafka"])
    assert result["penalties"]["missing_jd_keywords"] == 15.0


def test_skill_found_in_project_is_validated():
    result = validate_skills_with_projects(
        skills=["Python"], projects=STRONG_RESUME["projects"],
        experience_entries=[], embedder=None,
    )
    assert result["validation_percentage"] == 1.0
    assert result["skill_project_mapping"] == {"Python": ["Job Queue"]}
