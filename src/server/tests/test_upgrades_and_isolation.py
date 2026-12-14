from datetime import datetime, timedelta, timezone
import uuid
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.database.session import async_session_maker
from app.database.models import Opportunity, UserProfile, User
from app.opportunity_engine.eligibility_matcher import evaluate_eligibility
from app.ingestion.pipeline import classify_article_topic
from app.news_engine.summarizer import HybridSummarizer
from sqlalchemy import select


def test_cgpa_eligibility_never_assumes_pass():
    opp = Opportunity(
        title="Merit Fellowship Gate",
        category="scholarship",
        provider="IISc",
        description="High CGPA research fellowship",
        eligibility_rules={
            "education_level": ["undergraduate"],
            "min_cgpa": 8.0,
            "preferred_skills": ["Python", "PyTorch"],
            "competitiveness": "selective",
        },
        application_deadline=datetime.now(timezone.utc) + timedelta(days=30),
        official_url="https://iisc.ac.in",
        verification_status="officially_verified",
        status="open",
    )

    profile_missing_cgpa = UserProfile(
        user_id=99,
        country="India",
        state="Karnataka",
        education_level="undergraduate",
        course_or_degree="B.Tech Computer Science",
        academic_year=3,
        skills=["Python"],
        preferences={},
    )
    res_missing = evaluate_eligibility(profile_missing_cgpa, opp)
    assert res_missing.match_status == "POTENTIALLY_ELIGIBLE"
    assert any("CGPA" in u for u in res_missing.unknown_criteria)
    assert "PyTorch" in res_missing.missing_skills

    profile_with_cgpa = UserProfile(
        user_id=99,
        country="India",
        state="Karnataka",
        education_level="undergraduate",
        course_or_degree="B.Tech Computer Science",
        academic_year=3,
        skills=["Python", "PyTorch"],
        preferences={"cgpa": 8.9, "academic_verification_status": "INSTITUTIONALLY_VERIFIED"},
    )
    res_verified = evaluate_eligibility(profile_with_cgpa, opp)
    assert res_verified.match_status == "MATCHED"
    assert res_verified.win_probability > res_missing.win_probability
    assert "PyTorch" in res_verified.matching_skills


def test_topic_classifier_and_tailored_summarizer():
    topic = classify_article_topic(
        title="KDEM Announces Seed Grant for Bengaluru AI Startups",
        content="Karnataka Digital Economy Mission opens prototype grants.",
        source_category="karnataka_portal",
        source_name="KDEM",
    )
    assert topic == "Karnataka & Growth"

    summarizer = HybridSummarizer()
    res = summarizer._extractive_summarize(
        title="Open Source PyTorch Benchmark Releases 4-bit LLM Weights on GitHub",
        content=(
            "Engineers published open-source PyTorch quantized weights achieving 2.4x faster inference on laptops. "
            "The GitHub repository provides reproducible benchmarks, Docker containers, and Apache-2.0 licensing. "
            "Students can test multi-agent evaluation pipelines directly without cloud GPU cluster costs."
        ),
    )
    assert len(res.summary_bullets) == 3
    assert "portfolio" in (res.personal_impact or "").lower() or "benchmark" in (res.personal_impact or "").lower()
    assert len(res.practical_actions) >= 2


@pytest.mark.asyncio
async def test_multi_user_isolation_and_chance_optimizer():
    unique_email = f"isolated.{uuid.uuid4().hex[:8]}@example.in"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Register a fresh isolated user
        reg = await ac.post(
            "/api/auth/register",
            json={
                "full_name": "Kavya Tester",
                "email": unique_email,
                "password": "TestPassword2026!",
                "role": "STUDENT",
                "state": "Maharashtra",
                "course_or_degree": "B.Tech Information Technology",
            },
        )
        assert reg.status_code == 201
        token = reg.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 2. Verify saved items & applications start empty for this brand new user (isolated from User 1!)
        saved_res = await ac.get("/api/saved-items", headers=headers)
        assert saved_res.status_code == 200
        assert saved_res.json() == []

        apps_res = await ac.get("/api/applications", headers=headers)
        assert apps_res.status_code == 200
        assert apps_res.json() == []

        # 3. Verify Maharashtra user is NOT_ELIGIBLE for Karnataka State SSP Post-Matric Scholarship
        opps_res = await ac.get("/api/opportunities", headers=headers)
        assert opps_res.status_code == 200
        opps = opps_res.json()
        assert len(opps) >= 10
        ssp = next((o for o in opps if "Karnataka State Post-Matric" in o["title"]), None)
        assert ssp is not None
        assert ssp["match_status"] == "NOT_ELIGIBLE"
        assert "win_probability" in opps[0]
        assert "competitiveness" in opps[0]

        # 4. Verify Chance Optimizer responds with boosters & unlocked INR calculations
        opt_res = await ac.get("/api/opportunities/chance-optimizer", headers=headers)
        assert opt_res.status_code == 200
        opt = opt_res.json()
        assert opt["user_id"] == reg.json()["user"]["id"]
        assert opt["total_open_opportunities"] >= 10
        assert len(opt["profile_boosters"]) >= 2
        assert "top_quick_wins" in opt

        # 5. Boost skills for isolated user
        boost_res = await ac.post(
            "/api/opportunities/boost-skills",
            headers=headers,
            json={"skills": ["Kubernetes", "Docker"]},
        )
        assert boost_res.status_code == 200
        assert "Kubernetes" in boost_res.json()["skills"]

        # 6. Verify upgraded AI Application Kit uses isolated user's name & email + includes new sections
        target_opp = opps[0]
        kit_res = await ac.post(
            f"/api/opportunities/{target_opp['id']}/draft-application",
            headers=headers,
            json={"tone": "startup", "target_role": "AI Engineer"},
        )
        assert kit_res.status_code == 200
        kit = kit_res.json()
        assert kit["applicant_name"] == "Kavya Tester"
        assert unique_email in kit["statement_of_purpose"]
        assert len(kit["resume_bullets"]) == 3
        assert len(kit["interview_qa"]) == 3
        assert kit["readiness_score"] >= 20
        assert "faculty_endorsement_email" in kit

        # 7. Cleanup test-only user row from DB
        user_id = reg.json()["user"]["id"]
        async with async_session_maker() as db:
            u = (await db.execute(select(User).where(User.id == user_id))).scalars().first()
            if u:
                await db.delete(u)
                await db.commit()
