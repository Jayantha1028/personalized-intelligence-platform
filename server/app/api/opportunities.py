from typing import Optional, List, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from pydantic import BaseModel, ConfigDict
from app.database.session import get_db
from app.database.models import Opportunity, OpportunityMatch, UserProfile, User
from app.auth.security import get_current_user
from app.opportunity_engine.recalculator import recalculate_user_matches, seed_additional_verified_opportunities
from app.opportunity_engine.eligibility_matcher import evaluate_eligibility
from app.opportunity_engine.application_drafter import generate_application_kit
from app.opportunity_engine.calendar_generator import generate_single_event_ics, generate_bundle_ics
from app.opportunity_engine.chance_optimizer import compute_chance_optimizer

router = APIRouter(prefix="/opportunities")


class OpportunityResponse(BaseModel):
    id: int
    title: str
    category: str
    provider: str
    country: str
    region: str
    description: str
    benefit_type: str
    benefit_amount: Optional[float] = None
    currency: Optional[str] = "INR"
    benefit_summary: Optional[str] = None
    eligibility_rules: Dict[str, Any]
    application_deadline: Optional[datetime] = None
    official_url: str
    supporting_url: Optional[str] = None
    verification_status: str
    status: str
    match_status: Optional[str] = "UNKNOWN"
    fit_score: Optional[float] = 0.5
    win_probability: Optional[int] = 50
    competitiveness: Optional[str] = "Criteria + Merit"
    reasons: Optional[List[str]] = []
    passed_criteria: Optional[List[str]] = []
    failed_criteria: Optional[List[str]] = []
    missing_criteria: Optional[List[str]] = []
    unlock_actions: Optional[List[str]] = []
    matching_skills: Optional[List[str]] = []
    missing_skills: Optional[List[str]] = []

    model_config = ConfigDict(from_attributes=True)


@router.get("", response_model=List[OpportunityResponse])
async def list_opportunities(
    category: Optional[str] = Query(None, description="Category filter (scholarship, government_scheme, company_offer, career)"),
    status: Optional[str] = Query("open", description="Status filter (open, all, upcoming, closed)"),
    match_status: Optional[str] = Query(None, description="Filter by match status (MATCHED, POTENTIALLY_ELIGIBLE, etc)"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve normalized opportunities with user-scoped deterministic eligibility & win probability."""
    profile_stmt = select(UserProfile).where(UserProfile.user_id == current_user.id)
    profile = (await db.execute(profile_stmt)).scalars().first()

    query = select(Opportunity)
    if category and category.lower() != "all":
        query = query.where(Opportunity.category == category)
    if status and status.lower() != "all":
        query = query.where(Opportunity.status == status)

    opportunities = (await db.execute(query)).scalars().all()

    tier_priority = {"MATCHED": 3, "POTENTIALLY_ELIGIBLE": 2, "UNKNOWN": 1, "NOT_ELIGIBLE": 0}
    items = []
    for opp in opportunities:
        ev = evaluate_eligibility(profile, opp)
        if match_status and match_status.upper() != "ALL" and ev.match_status != match_status.upper():
            continue

        items.append(
            OpportunityResponse(
                id=opp.id,
                title=opp.title,
                category=opp.category,
                provider=opp.provider,
                country=opp.country,
                region=opp.region,
                description=opp.description,
                benefit_type=opp.benefit_type,
                benefit_amount=opp.benefit_amount,
                currency=opp.currency,
                benefit_summary=opp.benefit_summary,
                eligibility_rules=opp.eligibility_rules or {},
                application_deadline=opp.application_deadline,
                official_url=opp.official_url,
                supporting_url=opp.supporting_url,
                verification_status=opp.verification_status,
                status=opp.status,
                match_status=ev.match_status,
                fit_score=ev.fit_score,
                win_probability=ev.win_probability,
                competitiveness=ev.competitiveness,
                reasons=ev.reasons,
                passed_criteria=ev.passed_criteria,
                failed_criteria=ev.failed_criteria,
                missing_criteria=ev.unknown_criteria,
                unlock_actions=ev.unlock_actions,
                matching_skills=ev.matching_skills,
                missing_skills=ev.missing_skills,
            )
        )

    items.sort(
        key=lambda x: (
            tier_priority.get(x.match_status or "UNKNOWN", 0),
            x.win_probability or 0,
            x.fit_score or 0.0,
        ),
        reverse=True,
    )
    return items[offset : offset + limit]


@router.get("/chance-optimizer")
async def get_chance_optimizer(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Calculate total unlocked benefits, What-If profile boosters, and high-ROI actions to maximize selection odds."""
    return await compute_chance_optimizer(db, current_user.id)


class BoostSkillsRequest(BaseModel):
    skills: List[str]


@router.post("/boost-skills")
async def apply_recommended_skills(
    data: BoostSkillsRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add verified/learning target skills to profile and immediately recalculate opportunity win odds."""
    prof_res = await db.execute(select(UserProfile).where(UserProfile.user_id == current_user.id))
    profile = prof_res.scalars().first()
    if not profile:
        raise HTTPException(status_code=404, detail="User profile not found")

    existing = list(profile.skills or [])
    existing_lower = {s.lower() for s in existing}
    added_skills = []
    for s in data.skills:
        clean_s = s.strip()
        if clean_s and clean_s.lower() not in existing_lower:
            existing.append(clean_s)
            existing_lower.add(clean_s.lower())
            added_skills.append(clean_s)

    profile.skills = existing
    await db.commit()
    recalc = await recalculate_user_matches(db, current_user.id)
    optimizer = await compute_chance_optimizer(db, current_user.id)
    return {
        "status": "success",
        "added_skills": added_skills,
        "skills": profile.skills,
        "recalculation": recalc,
        "optimizer": optimizer,
    }


class CreateOpportunityRequest(BaseModel):
    title: str
    category: str
    provider: str
    country: str = "India"
    region: str = "National"
    description: str
    benefit_type: str = "financial"
    benefit_amount: Optional[float] = None
    currency: Optional[str] = "INR"
    benefit_summary: Optional[str] = None
    eligibility_rules: Dict[str, Any] = {}
    application_deadline: Optional[datetime] = None
    official_url: str
    supporting_url: Optional[str] = None
    verification_status: str = "officially_verified"


@router.post("/recalculate")
async def trigger_recalculation(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger seeding of new official opportunities and re-evaluating matches for the active user."""
    added = await seed_additional_verified_opportunities(db)
    result = await recalculate_user_matches(db, current_user.id)
    result["added_opportunities"] = added
    return result


@router.post("", response_model=OpportunityResponse)
async def create_opportunity(
    data: CreateOpportunityRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Register and normalize a newly verified opportunity with deterministic eligibility rules."""
    opp = Opportunity(
        title=data.title,
        category=data.category,
        provider=data.provider,
        country=data.country,
        region=data.region,
        description=data.description,
        benefit_type=data.benefit_type,
        benefit_amount=data.benefit_amount,
        currency=data.currency,
        benefit_summary=data.benefit_summary,
        eligibility_rules=data.eligibility_rules,
        application_deadline=data.application_deadline,
        official_url=data.official_url,
        supporting_url=data.supporting_url,
        verification_status=data.verification_status,
        status="open",
    )
    db.add(opp)
    await db.commit()
    await db.refresh(opp)

    await recalculate_user_matches(db, current_user.id)

    prof_res = await db.execute(select(UserProfile).where(UserProfile.user_id == current_user.id))
    profile = prof_res.scalars().first()
    ev = evaluate_eligibility(profile, opp)

    return OpportunityResponse(
        id=opp.id,
        title=opp.title,
        category=opp.category,
        provider=opp.provider,
        country=opp.country,
        region=opp.region,
        description=opp.description,
        benefit_type=opp.benefit_type,
        benefit_amount=opp.benefit_amount,
        currency=opp.currency,
        benefit_summary=opp.benefit_summary,
        eligibility_rules=opp.eligibility_rules or {},
        application_deadline=opp.application_deadline,
        official_url=opp.official_url,
        supporting_url=opp.supporting_url,
        verification_status=opp.verification_status,
        status=opp.status,
        match_status=ev.match_status,
        fit_score=ev.fit_score,
        win_probability=ev.win_probability,
        competitiveness=ev.competitiveness,
        reasons=ev.reasons,
        passed_criteria=ev.passed_criteria,
        failed_criteria=ev.failed_criteria,
        missing_criteria=ev.unknown_criteria,
        unlock_actions=ev.unlock_actions,
        matching_skills=ev.matching_skills,
        missing_skills=ev.missing_skills,
    )


@router.get("/export/all-deadlines.ics")
async def export_all_deadlines_ics(db: AsyncSession = Depends(get_db)):
    """Export all open deadlines as an aggregated RFC 5545 .ics iCalendar bundle with 24h & 48h reminder alarms."""
    stmt = select(Opportunity).where(
        Opportunity.application_deadline != None,
        Opportunity.status == "open",
    ).order_by(Opportunity.application_deadline)
    opps = (await db.execute(stmt)).scalars().all()

    ics_content = generate_bundle_ics(list(opps), calendar_name="Antigravity All Upcoming Deadlines")
    return Response(
        content=ics_content,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="antigravity-all-deadlines.ics"'},
    )


@router.get("/{opp_id}", response_model=OpportunityResponse)
async def get_opportunity(
    opp_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve full opportunity detail, official source link, and user-scoped criteria breakdown."""
    stmt = select(Opportunity).where(Opportunity.id == opp_id)
    opp = (await db.execute(stmt)).scalars().first()
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    prof_res = await db.execute(select(UserProfile).where(UserProfile.user_id == current_user.id))
    profile = prof_res.scalars().first()
    ev = evaluate_eligibility(profile, opp)

    return OpportunityResponse(
        id=opp.id,
        title=opp.title,
        category=opp.category,
        provider=opp.provider,
        country=opp.country,
        region=opp.region,
        description=opp.description,
        benefit_type=opp.benefit_type,
        benefit_amount=opp.benefit_amount,
        currency=opp.currency,
        benefit_summary=opp.benefit_summary,
        eligibility_rules=opp.eligibility_rules or {},
        application_deadline=opp.application_deadline,
        official_url=opp.official_url,
        supporting_url=opp.supporting_url,
        verification_status=opp.verification_status,
        status=opp.status,
        match_status=ev.match_status,
        fit_score=ev.fit_score,
        win_probability=ev.win_probability,
        competitiveness=ev.competitiveness,
        reasons=ev.reasons,
        passed_criteria=ev.passed_criteria,
        failed_criteria=ev.failed_criteria,
        missing_criteria=ev.unknown_criteria,
        unlock_actions=ev.unlock_actions,
        matching_skills=ev.matching_skills,
        missing_skills=ev.missing_skills,
    )


class ApplicationDraftRequest(BaseModel):
    tone: Optional[str] = "academic"  # "academic", "professional", "startup"
    target_role: Optional[str] = None
    custom_achievements: Optional[List[str]] = None


@router.post("/{opp_id}/draft-application")
async def draft_application(
    opp_id: int,
    data: ApplicationDraftRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate an AI-powered Statement of Purpose, Cold Email, Resume Bullets, Interview Prep, and Checklist tailored to the active user."""
    stmt = select(Opportunity).where(Opportunity.id == opp_id)
    opp = (await db.execute(stmt)).scalars().first()
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    profile_stmt = select(UserProfile).where(UserProfile.user_id == current_user.id)
    profile = (await db.execute(profile_stmt)).scalars().first()

    kit = await generate_application_kit(
        opp=opp,
        profile=profile,
        user=current_user,
        tone=data.tone or "academic",
        target_role=data.target_role,
        custom_achievements=data.custom_achievements,
    )
    return kit


@router.get("/{opp_id}/calendar.ics")
async def export_single_deadline_ics(opp_id: int, db: AsyncSession = Depends(get_db)):
    """Export single opportunity deadline as an RFC 5545 standard .ics iCalendar file."""
    stmt = select(Opportunity).where(Opportunity.id == opp_id)
    opp = (await db.execute(stmt)).scalars().first()
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    ics_content = generate_single_event_ics(opp)
    filename = f"deadline-opp-{opp_id}.ics"
    return Response(
        content=ics_content,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
