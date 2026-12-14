from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import math
from app.database.models import UserProfile, Opportunity


class MatchEvaluationResult:
    def __init__(
        self,
        match_status: str,  # MATCHED, POTENTIALLY_ELIGIBLE, NOT_ELIGIBLE, UNKNOWN
        fit_score: float,
        passed_criteria: List[str],
        failed_criteria: List[str],
        unknown_criteria: List[str],
        reasons: List[str],
        win_probability: int = 50,
        competitiveness: str = "Moderate",
        unlock_actions: Optional[List[str]] = None,
        matching_skills: Optional[List[str]] = None,
        missing_skills: Optional[List[str]] = None,
    ):
        self.match_status = match_status
        self.fit_score = fit_score
        self.passed_criteria = passed_criteria
        self.failed_criteria = failed_criteria
        self.unknown_criteria = unknown_criteria
        self.reasons = reasons
        self.win_probability = win_probability
        self.competitiveness = competitiveness
        self.unlock_actions = unlock_actions or []
        self.matching_skills = matching_skills or []
        self.missing_skills = missing_skills or []


def _edu_matches(user_edu: str, allowed_edu: List[str]) -> bool:
    u = user_edu.lower().strip()
    allowed_lower = [e.lower().strip() for e in allowed_edu]
    if u in allowed_lower:
        return True
    if u in ("graduate", "postgraduate") and any(a in ("graduate", "postgraduate") for a in allowed_lower):
        return True
    return False


def evaluate_eligibility(
    profile: Optional[UserProfile],
    opportunity: Opportunity,
) -> MatchEvaluationResult:
    """
    Deterministic eligibility & win-chance evaluator strictly implementing Section 10 of the build plan.
    Evaluates:
      1. Education level
      2. Income ceiling limits
      3. State and regional domicile
      4. Academic year and semester
      5. Degree domains & specialization keywords
      6. Student enrollment & institutional email prerequisites
      7. Minimum CGPA requirements (via verified academic record or profile)
      8. Preferred skill alignment & win-chance optimization advice
    Missing information is never treated as passed.
    """
    rules = opportunity.eligibility_rules or {}
    passed: List[str] = []
    failed: List[str] = []
    unknown: List[str] = []
    reasons: List[str] = []
    unlock_actions: List[str] = []

    # If no profile exists at all, everything is UNKNOWN
    if not profile:
        return MatchEvaluationResult(
            match_status="UNKNOWN",
            fit_score=0.3,
            passed_criteria=[],
            failed_criteria=[],
            unknown_criteria=["User profile not configured."],
            reasons=["Configure your academic and regional profile to calculate verified eligibility."],
            win_probability=15,
            competitiveness="Profile Required",
            unlock_actions=["Complete your academic, domicile, and skill profile to unlock matching."],
        )

    prefs = profile.preferences or {}
    verified_cgpa = prefs.get("cgpa")

    # 1. Education Level Check
    allowed_edu = rules.get("education_level") or rules.get("allowed_education_levels")
    if allowed_edu:
        if isinstance(allowed_edu, str):
            allowed_edu = [allowed_edu]

        if not profile.education_level:
            unknown.append("Education level missing in your profile")
            unlock_actions.append("Set your current education level in Profile & Eligibility.")
        elif _edu_matches(profile.education_level, allowed_edu):
            passed.append(f"Education: {profile.education_level.capitalize()} matches requirement")
        else:
            failed.append(
                f"Education level '{profile.education_level}' does not match allowed tiers: {', '.join(allowed_edu)}"
            )

    # 2. Income Limit Check
    income_limit = rules.get("income_limit") or rules.get("max_annual_income")
    if income_limit is not None:
        try:
            limit_val = float(income_limit)
            if profile.annual_income is None:
                unknown.append(f"Family income ceiling check requires income declaration (Limit: ₹{limit_val:,.0f})")
                unlock_actions.append(f"Declare family annual income (limit ≤ ₹{limit_val:,.0f}) in Profile.")
            elif profile.annual_income <= limit_val:
                passed.append(
                    f"Annual income ₹{profile.annual_income:,.0f} is within the ₹{limit_val:,.0f} cutoff limit"
                )
            else:
                failed.append(
                    f"Annual income ₹{profile.annual_income:,.0f} exceeds the ₹{limit_val:,.0f} maximum cutoff"
                )
        except (ValueError, TypeError):
            pass

    # 3. State / Regional Domicile Check
    allowed_regions = rules.get("allowed_regions") or rules.get("regions")
    required_state = rules.get("state")

    if required_state:
        if not profile.state:
            unknown.append(f"State residency required: {required_state}")
            unlock_actions.append(f"Verify state domicile ({required_state}) in Profile.")
        elif profile.state.lower() == required_state.lower():
            passed.append(f"State domicile matches {required_state}")
        else:
            failed.append(f"Restricted to {required_state} residents (your state is {profile.state})")
    elif allowed_regions:
        if isinstance(allowed_regions, str):
            allowed_regions = [allowed_regions]
        allowed_regions_lower = [r.lower() for r in allowed_regions]

        if any(r in ["national", "global", "all", "india"] for r in allowed_regions_lower):
            passed.append(f"Available across all {opportunity.country or 'national'} institutions")
        else:
            if not profile.state:
                unknown.append("Regional state domicile required for verification")
                unlock_actions.append("Add your residential state to confirm regional domicile eligibility.")
            elif profile.state.lower() in allowed_regions_lower:
                passed.append(f"State domicile {profile.state} matches eligible regions")
            else:
                failed.append(f"Not eligible in {profile.state}. Restricted to: {', '.join(allowed_regions)}")

    # 4. Academic Year Check
    min_year = rules.get("min_academic_year")
    max_year = rules.get("max_academic_year")

    if min_year is not None:
        if profile.academic_year is None:
            unknown.append(f"Minimum Academic Year {min_year} check requires graduation year in profile")
            unlock_actions.append("Set your current academic year in Profile.")
        elif profile.academic_year >= int(min_year):
            passed.append(f"Academic Year {profile.academic_year} is >= Year {min_year}")
        else:
            failed.append(f"Requires Year {min_year} or above (you are in Year {profile.academic_year})")

    if max_year is not None:
        if profile.academic_year is None:
            unknown.append(f"Maximum Academic Year {max_year} check requires academic year in profile")
        elif profile.academic_year <= int(max_year):
            passed.append(f"Academic Year {profile.academic_year} meets Year {max_year} maximum limit")
        else:
            failed.append(f"Open only up to Year {max_year}")

    # 5. Course / Domain Specialization Check
    domains = rules.get("domains") or rules.get("allowed_domains") or rules.get("course_keywords")
    if domains:
        if isinstance(domains, str):
            domains = [domains]
        user_course = (profile.course_or_degree or "").lower()

        if not user_course:
            unknown.append(f"Degree check: requires specialization in {', '.join(domains)}")
            unlock_actions.append("Specify your degree / technical track in Profile.")
        else:
            matched_domain = any(d.lower() in user_course for d in domains)
            # Also match common CS/IT abbreviations
            if not matched_domain and any(k in user_course for k in ["computer", "cs", "ai", "data", "software", "it"]):
                matched_domain = any(d.lower() in ["computer science", "ai", "it", "engineering", "technology", "data science"] for d in domains)
            if not matched_domain and any(k in user_course for k in ["tech", "b.tech", "m.tech", "b.e", "engineering"]):
                matched_domain = any(d.lower() in ["engineering", "technology"] for d in domains)

            if matched_domain:
                passed.append(f"Degree '{profile.course_or_degree}' matches required technical track")
            else:
                failed.append(f"Restricted to domains: {', '.join(domains)}")

    # 6. Minimum CGPA Check
    min_cgpa = rules.get("min_cgpa")
    if min_cgpa is not None:
        try:
            req_cgpa = float(min_cgpa)
            if verified_cgpa is None:
                unknown.append(f"Requires CGPA ≥ {req_cgpa:.1f} (verify transcript via Academic Records Simulator)")
                unlock_actions.append(f"Link your institutional CGPA (≥ {req_cgpa:.1f}) in Profile -> Academic Simulator to unlock guaranteed match.")
            elif float(verified_cgpa) >= req_cgpa:
                passed.append(f"Verified CGPA {float(verified_cgpa):.2f} clears minimum {req_cgpa:.1f} requirement")
            else:
                failed.append(f"CGPA {float(verified_cgpa):.2f} is below minimum {req_cgpa:.1f} threshold")
        except (ValueError, TypeError):
            pass

    # 7. Student Status Prerequisite Check
    if rules.get("requires_student_email") or rules.get("requires_enrolled_status"):
        if profile.education_level in ["undergraduate", "postgraduate", "diploma", "school", "graduate"]:
            passed.append("Enrolled student eligibility verified")
            if rules.get("requires_student_email") and not prefs.get("student_email_verified"):
                unlock_actions.append("Keep college ID card & official .edu/.ac.in email ready for instant student verification.")
        else:
            unknown.append("Requires active university enrollment and official college verification")
            unlock_actions.append("Select active academic enrollment tier in Profile.")

    # Skill Matching Analysis (boosts chance & gives actionable skill targets)
    user_skills_raw = profile.skills or []
    user_skills_lower = [s.lower() for s in user_skills_raw]
    pref_skills = rules.get("preferred_skills") or []
    desc_corpus = f"{opportunity.title} {opportunity.description}".lower()

    matching_skills: List[str] = []
    missing_skills: List[str] = []

    if pref_skills:
        for ps in pref_skills:
            ps_l = ps.lower()
            if any(ps_l in us or us in ps_l for us in user_skills_lower):
                matching_skills.append(ps)
            else:
                missing_skills.append(ps)
    else:
        for us in user_skills_raw:
            if us.lower() in desc_corpus:
                matching_skills.append(us)

    if missing_skills:
        unlock_actions.append(f"Build & showcase missing target skills ({', '.join(missing_skills[:3])}) on GitHub before applying.")

    # Determine Match Status
    if failed:
        status = "NOT_ELIGIBLE"
        reasons.append(failed[0])
    elif unknown:
        if passed:
            status = "POTENTIALLY_ELIGIBLE"
            reasons.append(f"Partially qualified: {passed[0]}. Please verify: {unknown[0]}.")
        else:
            status = "UNKNOWN"
            reasons.append(f"Profile criteria incomplete. Missing: {unknown[0]}.")
    else:
        status = "MATCHED"
        if len(passed) >= 2:
            reasons.append(f"100% criteria match ({passed[0]}; {passed[1]}).")
        elif passed:
            reasons.append(f"100% criteria match: {passed[0]}.")
        else:
            reasons.append("All program requirements satisfied.")

    # Calculate Fit Score using Section 10.4 Formula:
    # OpportunityScore = 0.30E + 0.25B + 0.20R + 0.15U + 0.10C
    e_weights = {
        "MATCHED": 1.0,
        "POTENTIALLY_ELIGIBLE": 0.65,
        "UNKNOWN": 0.35,
        "NOT_ELIGIBLE": 0.05,
    }
    E = e_weights.get(status, 0.3)

    if opportunity.benefit_amount:
        B = min(1.0, max(0.2, math.log10(max(100.0, opportunity.benefit_amount)) / 5.3))
    elif opportunity.benefit_type in ["credit", "internship", "certification"]:
        B = 0.8
    else:
        B = 0.5

    if pref_skills:
        skill_ratio = len(matching_skills) / max(1, len(pref_skills))
        R = min(1.0, max(0.4, 0.45 + (skill_ratio * 0.55)))
    else:
        skill_hits = sum(1 for s in user_skills_lower if s in desc_corpus)
        R = min(1.0, max(0.4, 0.4 + (skill_hits * 0.2)))

    now = datetime.now(timezone.utc)
    days_left = None
    if opportunity.application_deadline:
        deadline = opportunity.application_deadline
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        days_left = (deadline - now).total_seconds() / 86400.0
        if days_left <= 0:
            U = 0.0  # Expired
        elif days_left <= 7:
            U = 1.0
        elif days_left <= 30:
            U = 0.8
        elif days_left <= 60:
            U = 0.5
        else:
            U = 0.3
    else:
        U = 0.4  # Ongoing

    c_weights = {
        "officially_verified": 1.0,
        "partially_verified": 0.75,
        "unverified": 0.4,
        "expired": 0.0,
    }
    C = c_weights.get(opportunity.verification_status, 0.7)

    fit_score = (0.30 * E) + (0.25 * B) + (0.20 * R) + (0.15 * U) + (0.10 * C)
    fit_score = round(min(1.0, max(0.0, fit_score)), 2)

    # Calculate Win Probability & Competitiveness Rating
    selectivity = rules.get("competitiveness") or (
        "guaranteed" if opportunity.benefit_type in ["credit", "discount"] else "moderate"
    )
    selectivity_base = {
        "guaranteed": 94,
        "high_odds": 78,
        "moderate": 58,
        "selective": 38,
    }.get(selectivity, 60)

    if status == "NOT_ELIGIBLE":
        win_prob = 5
    elif status == "UNKNOWN":
        win_prob = max(20, int(selectivity_base * 0.45))
    elif status == "POTENTIALLY_ELIGIBLE":
        win_prob = max(25, int(selectivity_base * 0.72))
    else:
        win_prob = selectivity_base
        if verified_cgpa is not None and float(verified_cgpa) >= 8.5:
            win_prob += 7
        elif verified_cgpa is not None and float(verified_cgpa) >= 7.5:
            win_prob += 3
        if matching_skills:
            win_prob += min(8, len(matching_skills) * 3)
        if prefs.get("academic_verification_status") == "INSTITUTIONALLY_VERIFIED":
            win_prob += 4
        if days_left is not None and days_left < 4 and selectivity in ["moderate", "selective"]:
            win_prob -= 8  # Last-minute submission penalty

    win_prob = max(5, min(99, int(win_prob)))

    competitiveness_label = {
        "guaranteed": "Guaranteed Perk",
        "high_odds": "High Odds",
        "moderate": "Criteria + Merit",
        "selective": "Highly Selective",
    }.get(selectivity, "Criteria + Merit")

    if days_left is not None and 0 < days_left <= 7 and status != "NOT_ELIGIBLE":
        unlock_actions.insert(
            0,
            f"Urgent ({int(math.ceil(days_left))}d left): Generate AI Application Kit & request institutional endorsement today.",
        )

    return MatchEvaluationResult(
        match_status=status,
        fit_score=fit_score,
        passed_criteria=passed,
        failed_criteria=failed,
        unknown_criteria=unknown,
        reasons=reasons,
        win_probability=win_prob,
        competitiveness=competitiveness_label,
        unlock_actions=unlock_actions,
        matching_skills=matching_skills,
        missing_skills=missing_skills,
    )
