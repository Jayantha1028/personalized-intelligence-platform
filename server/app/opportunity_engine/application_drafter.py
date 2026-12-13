import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import httpx
from app.config import settings
from app.database.models import Opportunity, UserProfile, User
from app.opportunity_engine.eligibility_matcher import evaluate_eligibility, MatchEvaluationResult


async def generate_application_kit(
    opp: Opportunity,
    profile: Optional[UserProfile],
    user: Optional[User],
    tone: str = "academic",
    target_role: Optional[str] = None,
    custom_achievements: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Generates a comprehensive, evidence-grounded winning application kit:
    1. Statement of Purpose (SOP) / Motivation Letter
    2. Cold Outreach Email + Faculty Endorsement / Bonafide Request Template
    3. Tailored Resume Bullet Points
    4. Panel Interview Prep Q&A Frameworks
    5. Prerequisite Document Checklist & Readiness Score
    """
    applicant_name = user.full_name if user and user.full_name else "Candidate"
    applicant_email = user.email if user and user.email else "applicant@example.in"
    degree = profile.course_or_degree if profile and profile.course_or_degree else "B.Tech Computer Science"
    year = f"Year {profile.academic_year}" if profile and profile.academic_year else "Undergraduate Student"
    state = profile.state if profile and profile.state else "Karnataka"
    skills = profile.skills if profile and profile.skills else ["Python", "FastAPI", "Machine Learning", "Cloud"]
    headline = profile.headline if profile and profile.headline else f"{degree} student building applied AI and scalable systems."
    prefs = (profile.preferences or {}) if profile else {}
    verified_cgpa = prefs.get("cgpa")
    mentor = prefs.get("mentor") or "Faculty Advisor"

    ev = evaluate_eligibility(profile, opp)

    achievements = custom_achievements or _build_tailored_achievements(
        degree=degree,
        state=state,
        skills=skills,
        verified_cgpa=verified_cgpa,
        matching_skills=ev.matching_skills,
    )

    if settings.GEMINI_API_KEY:
        try:
            kit = await _generate_with_gemini(
                opp=opp,
                ev=ev,
                applicant_name=applicant_name,
                applicant_email=applicant_email,
                degree=degree,
                year=year,
                state=state,
                skills=skills,
                headline=headline,
                achievements=achievements,
                verified_cgpa=verified_cgpa,
                mentor=mentor,
                tone=tone,
                target_role=target_role,
            )
            if kit:
                return kit
        except Exception:
            pass

    return _generate_deterministic_kit(
        opp=opp,
        ev=ev,
        applicant_name=applicant_name,
        applicant_email=applicant_email,
        degree=degree,
        year=year,
        state=state,
        skills=skills,
        headline=headline,
        achievements=achievements,
        verified_cgpa=verified_cgpa,
        mentor=mentor,
        tone=tone,
        target_role=target_role,
    )


def _build_tailored_achievements(
    degree: str,
    state: str,
    skills: List[str],
    verified_cgpa: Any,
    matching_skills: List[str],
) -> List[str]:
    top_skills = matching_skills[:3] if matching_skills else skills[:3]
    academic_line = (
        f"Sustained verified {float(verified_cgpa):.2f}/10.0 CGPA standing in {degree}"
        if verified_cgpa is not None
        else f"Strong academic foundation in core algorithms, systems architecture, and {degree}"
    )
    return [
        academic_line,
        f"Architected and deployed full-stack / applied engineering systems utilizing {', '.join(top_skills)}",
        f"Active open-source & regional tech contributor across {state} developer and research initiatives",
    ]


def _generate_deterministic_kit(
    opp: Opportunity,
    ev: MatchEvaluationResult,
    applicant_name: str,
    applicant_email: str,
    degree: str,
    year: str,
    state: str,
    skills: List[str],
    headline: str,
    achievements: List[str],
    verified_cgpa: Any,
    mentor: str,
    tone: str,
    target_role: Optional[str],
) -> Dict[str, Any]:
    skills_str = ", ".join(skills)
    aligned_skills = ev.matching_skills if ev.matching_skills else skills[:3]
    aligned_str = ", ".join(aligned_skills)
    deadline_str = opp.application_deadline.strftime("%B %d, %Y") if opp.application_deadline else "Upcoming Cycle"
    benefit_highlight = opp.benefit_summary or (f"₹{opp.benefit_amount:,.0f}" if opp.benefit_amount else "institutional sponsorship")
    role_clause = f" as a {target_role}" if target_role else ""
    cgpa_badge = f" (CGPA: {float(verified_cgpa):.2f}/10.0)" if verified_cgpa is not None else ""

    if tone == "startup":
        opening_hook = (
            f"I am applying for the {opp.title}{role_clause} hosted by {opp.provider}. As an execution-focused "
            f"{year} builder from {state}{cgpa_badge}, I ship production-ready tools centered on {aligned_str}."
        )
        closer = f"I look forward to demonstrating how our engineering velocity and deployed prototypes align directly with {opp.provider}'s charter."
    elif tone == "professional":
        opening_hook = (
            f"Please accept my application for {opp.title}{role_clause} with {opp.provider}. Combining rigorous "
            f"{degree} training{cgpa_badge} with practical delivery in {skills_str}, I am prepared to contribute from day one."
        )
        closer = f"Thank you for considering my candidacy. I welcome an opportunity to discuss how my execution track record supports {opp.provider}'s goals."
    else:
        opening_hook = (
            f"I am pleased to submit my statement of purpose for {opp.title}{role_clause}, administered by {opp.provider}. "
            f"As a dedicated {year} {degree} scholar in {state}{cgpa_badge}, my research and engineering focus explores principled, high-reliability systems."
        )
        closer = f"Support through {opp.title} will decisively accelerate my technical research trajectory and multiply tangible outcomes within our engineering ecosystem."

    criteria_statement = (
        f"Verified alignment includes: {'; '.join(ev.passed_criteria[:3])}."
        if ev.passed_criteria
        else "My academic profile and regional domicile match the published program requirements."
    )

    sop = f"""STATEMENT OF PURPOSE & MOTIVATION LETTER

Target Opportunity: {opp.title}
Provider: {opp.provider}
Applicant: {applicant_name} ({year}, {degree}){cgpa_badge}
Domicile: {state}, India

1. ACADEMIC & TECHNICAL FOUNDATION
{opening_hook} Through core coursework in {degree} alongside independent systems engineering, I have built verifiable proficiency in {skills_str}. My background ({headline}) reflects consistent depth in delivering tested, reproducible solutions.

2. DIRECT ALIGNMENT WITH {opp.provider.upper()}
{opp.title} addresses an essential frontier: {opp.description[:280]} {criteria_statement} Leveraging {benefit_highlight} removes infrastructure and resource bottlenecks, allowing me to scale high-rigor deliverables on schedule.

3. DEMONSTRATED EXPERIENCE & CORE COMPETENCIES
• {achievements[0]}
• {achievements[1]}
• {achievements[2]}
Specifically, hands-on work with {aligned_str} equips me to ramp rapidly and maintain institutional quality standards expected by {opp.provider}.

4. COMMITMENT & SUBMISSION READINESS
{closer} I have reviewed all guidelines published at {opp.official_url} and prepared my documentation ahead of the {deadline_str} deadline.

Respectfully submitted,
{applicant_name}
Email: {applicant_email}
Location: {state}, India"""

    email_subject = f"Application Inquiry & Dossier: {opp.title} — {applicant_name} ({year}, {degree})"
    email_pitch = f"""Dear Coordinators / Selection Panel at {opp.provider},

My name is {applicant_name}, a {year} {degree} candidate in {state}{cgpa_badge}. I have submitted / am preparing my formal application for {opp.title}{role_clause} and wanted to share a concise profile brief for your consideration.

Candidate Snapshot:
• Aligned Competencies: {aligned_str}
• Verified Standing: {criteria_statement}
• Core Focus: {headline}
• Why {opp.provider}: Ready to leverage {benefit_highlight} toward verifiable deliverables and measurable impact.

Full supporting transcripts, links, and project documentation are included in my submission portal dossier. Thank you very much for your time and review.

Warm regards,
{applicant_name}
{degree} | {state}, India
Email: {applicant_email}
Official Portal: {opp.official_url}"""

    faculty_endorsement_email = f"""Subject: Request for Bonafide / Endorsement Letter — {opp.title} (Deadline: {deadline_str})

Dear {mentor},

I hope you are doing well.

I am applying for the {opp.title} offered by {opp.provider} (deadline: {deadline_str}). My profile has already matched key eligibility criteria{cgpa_badge}, and the application requires an institutional verification / recommendation note confirming my current enrollment in {year} {degree}.

Could you kindly endorse my application or guide me to the department bonafide desk at your convenience this week? I have attached a draft summary of my SOP, transcripts, and project portfolio for quick reference.

Thank you for your guidance and support!

Sincerely,
{applicant_name}
{degree} ({year}) | {applicant_email}"""

    resume_bullets = [
        f"Engineered scalable software & data pipelines in {', '.join(aligned_skills[:3])}, achieving verifiable modular test coverage and sub-second API responsiveness.",
        f"Directly aligned academic focus ({degree}{cgpa_badge}) with {opp.provider} priorities across {opp.category.replace('_', ' ')} innovation and applied architecture.",
        f"Built & documented end-to-end production prototypes utilizing {', '.join(skills[:4])}, ready for technical review during {opp.title} evaluation.",
    ]

    interview_qa = [
        {
            "question": f"Why are you specifically applying for {opp.title} at {opp.provider}, and why now?",
            "strategy": f"Connect your current {year} milestones in {degree} directly with {opp.title}'s exact mandate ({benefit_highlight}). Mention concrete work in {', '.join(aligned_skills[:2])} rather than generic enthusiasm.",
        },
        {
            "question": f"Tell us about a challenging system or technical problem you solved using {', '.join(aligned_skills[:2])}.",
            "strategy": "Use STAR format (Situation -> Task -> Architecture/Action -> Quantified Result). Emphasize debugging trade-offs, benchmarks, or test automation rather than surface-level features.",
        },
        {
            "question": "How will you maximize outcomes or research deliverables during/after receiving this benefit?",
            "strategy": f"Lay out a clear 30/60/90-day milestone plan tied to public deliverables (open-source commits, prototype deployment, or paper abstract) leveraging {benefit_highlight}.",
        },
    ]

    checklist = [
        f"Confirmed institutional enrollment proof / bonafide letter for {degree} ({year})",
        (f"Verified official academic transcript showing {float(verified_cgpa):.2f} CGPA"
         if verified_cgpa is not None
         else "Certified institutional marksheets / CGPA transcript (sync Academic Simulator in Profile)"),
        f"Proof of domicile / regional eligibility in {state} (if mandated by portal)",
        f"Updated technical resume featuring tailored bullets for {', '.join(aligned_skills[:2])}",
        f"Proof of institutional student email (.edu / .ac.in) and Aadhaar / College ID",
        f"Complete online portal application submitted at {opp.official_url} before {deadline_str}",
    ]
    for uc in ev.unknown_criteria[:2]:
        checklist.insert(0, f"[ACTION REQUIRED TO VERIFY]: {uc}")

    strategic_tips = [
        f"Submit at least 5-7 days ahead of {deadline_str}; govt & university portals routinely experience traffic timeouts in the final 48h.",
        f"Mirror {opp.provider}'s exact keywords ({', '.join(aligned_skills[:3])}) across your SOP opening paragraph and resume header.",
        f"Win Estimate: {ev.win_probability}% ({ev.competitiveness}). " + (ev.unlock_actions[0] if ev.unlock_actions else "Ensure all documents match name/roll-number formatting cleanly."),
        "Attach live GitHub repositories with clean READMEs + architecture diagrams—evaluators rarely clone undocumented repos.",
    ]

    # Readiness Score based on matched criteria + academic verification + missing items
    readiness = 72
    if ev.match_status == "MATCHED":
        readiness += 14
    elif ev.match_status == "NOT_ELIGIBLE":
        readiness = 25
    if verified_cgpa is not None:
        readiness += 8
    if ev.missing_skills:
        readiness -= min(10, len(ev.missing_skills) * 3)
    if ev.unknown_criteria:
        readiness -= min(15, len(ev.unknown_criteria) * 6)
    readiness_score = max(20, min(98, readiness))

    return {
        "opportunity_id": opp.id,
        "opportunity_title": opp.title,
        "provider": opp.provider,
        "applicant_name": applicant_name,
        "tone": tone,
        "win_probability": ev.win_probability,
        "readiness_score": readiness_score,
        "competitiveness": ev.competitiveness,
        "statement_of_purpose": sop.strip(),
        "cold_email_subject": email_subject.strip(),
        "cold_email_pitch": email_pitch.strip(),
        "faculty_endorsement_email": faculty_endorsement_email.strip(),
        "resume_bullets": resume_bullets,
        "interview_qa": interview_qa,
        "application_checklist": checklist,
        "strategic_tips": strategic_tips,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


async def _generate_with_gemini(
    opp: Opportunity,
    ev: MatchEvaluationResult,
    applicant_name: str,
    applicant_email: str,
    degree: str,
    year: str,
    state: str,
    skills: List[str],
    headline: str,
    achievements: List[str],
    verified_cgpa: Any,
    mentor: str,
    tone: str,
    target_role: Optional[str],
) -> Optional[Dict[str, Any]]:
    api_key = settings.GEMINI_API_KEY.strip() if settings.GEMINI_API_KEY else ""
    if not api_key:
        return None

    base_kit = _generate_deterministic_kit(
        opp=opp,
        ev=ev,
        applicant_name=applicant_name,
        applicant_email=applicant_email,
        degree=degree,
        year=year,
        state=state,
        skills=skills,
        headline=headline,
        achievements=achievements,
        verified_cgpa=verified_cgpa,
        mentor=mentor,
        tone=tone,
        target_role=target_role,
    )

    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
    prompt = f"""Refine and personalize this {tone} application package WITHOUT fabricating credentials or changing factual numbers.
Applicant: {applicant_name}, {degree} ({year}), {state}, email {applicant_email}, skills: {', '.join(skills)}, CGPA: {verified_cgpa}.
Opportunity: {opp.title} by {opp.provider}. Benefit: {opp.benefit_summary}.
Return JSON with keys: statement_of_purpose (string), cold_email_pitch (string), resume_bullets (list of 3 strings), strategic_tips (list of 4 strings)."""

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(
                endpoint,
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.3, "response_mime_type": "application/json"},
                },
            )
            if resp.status_code == 200:
                text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(text)
                if parsed.get("statement_of_purpose"):
                    base_kit["statement_of_purpose"] = parsed["statement_of_purpose"]
                if parsed.get("cold_email_pitch"):
                    base_kit["cold_email_pitch"] = parsed["cold_email_pitch"]
                if isinstance(parsed.get("resume_bullets"), list) and parsed["resume_bullets"]:
                    base_kit["resume_bullets"] = parsed["resume_bullets"][:4]
                if isinstance(parsed.get("strategic_tips"), list) and parsed["strategic_tips"]:
                    base_kit["strategic_tips"] = parsed["strategic_tips"][:4]
                return base_kit
    except Exception:
        return None
    return None
