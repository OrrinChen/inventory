from __future__ import annotations

from pathlib import Path

DOCS = {
    "readme": Path("README.md"),
    "case_study": Path("docs/case_study.md"),
    "s_case_study": Path("docs/s_case_study.md"),
    "interview_qa": Path("docs/interview_qa.md"),
    "resume_bullets": Path("docs/resume_bullets.md"),
    "project_one_pager": Path("docs/project_one_pager.md"),
}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8").lower()


def test_phase16_closeout_docs_exist_and_cover_interview_lengths() -> None:
    for path in DOCS.values():
        assert path.exists(), f"missing {path}"
        assert path.stat().st_size > 0, f"empty {path}"

    case_study = _read(DOCS["case_study"])

    assert "forecast accuracy != decision quality" in case_study
    assert "10-minute" in case_study
    assert "20-minute" in case_study
    assert "40-minute" in case_study
    assert "simulated scenario outcomes" in case_study
    assert "not true walmart inventory" in case_study


def test_s_case_study_is_public_facing_and_boundary_safe() -> None:
    case_study = _read(DOCS["s_case_study"])

    assert "when better forecasts make worse inventory decisions" in case_study
    assert "lowest forecast error != lowest simulated inventory cost" in case_study
    assert "../artifacts/plots/rmse_rank_vs_inventory_cost_rank.png" in case_study
    assert "500-item expanded-foods" in case_study
    assert "scenario-based simulated costs" in case_study
    assert "not true retailer operations logs" in case_study
    assert "not a monolithic full-m5 run" in case_study


def test_readme_surfaces_public_reproduction_boundary() -> None:
    readme = _read(DOCS["readme"])

    assert "simulated inventory decision layer" in readme
    assert "artifacts/plots/rmse_rank_vs_inventory_cost_rank.png" in readme
    assert "public reproduction paths" in readme
    assert "synthetic path first" in readme
    assert "optional real-m5 path" in readme
    assert "does not commit or distribute raw m5 data" in readme


def test_phase16_interview_qa_covers_required_topics() -> None:
    qa = _read(DOCS["interview_qa"])

    required_topics = [
        "why not optimize rmse",
        "why conformal intervals",
        "why lightgbm",
        "why m5",
        "how is leakage avoided",
        "how is lead time simulated",
        "why lost sales first",
        "what changes under backorders",
        "what is decision regret",
        "what would change with real company data",
        "how would this be productionized",
    ]
    for topic in required_topics:
        assert topic in qa

    assert "no real inventory logs" in qa
    assert "simulated" in qa


def test_phase16_resume_bullets_are_honest_about_m5_limits() -> None:
    bullets = _read(DOCS["resume_bullets"])

    assert "decision-focused inventory optimization" in bullets
    assert "m5 retail demand" in bullets
    assert "simulated" in bullets
    assert "not true walmart inventory" in bullets
    assert "conformal" in bullets
    assert "capacity" in bullets


def test_phase16_one_pager_is_reviewer_ready() -> None:
    one_pager = _read(DOCS["project_one_pager"])

    for heading in [
        "problem",
        "method",
        "assumptions",
        "main results",
        "limitations",
        "reproduction",
    ]:
        assert heading in one_pager

    assert "artifacts/manifest.json" in one_pager
    assert "python3 -m src.evaluation.run_all_reports" in one_pager
