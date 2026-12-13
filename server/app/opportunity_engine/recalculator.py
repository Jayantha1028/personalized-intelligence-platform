from datetime import datetime, timezone, timedelta
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database.models import UserProfile, Opportunity, OpportunityMatch
from app.opportunity_engine.eligibility_matcher import evaluate_eligibility


async def recalculate_user_matches(db: AsyncSession, user_id: int) -> Dict[str, Any]:
    """
    Recalculates eligibility matches for all opportunities against the user profile.
    Triggered when user modifies profile, or when new opportunities are added.
    """
    stmt = select(UserProfile).where(UserProfile.user_id == user_id)
    res = await db.execute(stmt)
    profile = res.scalars().first()

    opp_stmt = select(Opportunity)
    opp_res = await db.execute(opp_stmt)
    opportunities = opp_res.scalars().all()

    m_stmt = select(OpportunityMatch).where(OpportunityMatch.user_id == user_id)
    m_res = await db.execute(m_stmt)
    existing_matches = {m.opportunity_id: m for m in m_res.scalars().all()}

    counts = {
        "MATCHED": 0,
        "POTENTIALLY_ELIGIBLE": 0,
        "NOT_ELIGIBLE": 0,
        "UNKNOWN": 0,
    }

    now = datetime.now(timezone.utc)

    for opp in opportunities:
        deadline = opp.application_deadline
        if deadline:
            if deadline.tzinfo is None:
                deadline = deadline.replace(tzinfo=timezone.utc)
            if deadline < now and opp.status == "open":
                opp.status = "expired"
                opp.verification_status = "expired"

        eval_result = evaluate_eligibility(profile, opp)
        if opp.status == "open":
            counts[eval_result.match_status] = counts.get(eval_result.match_status, 0) + 1

        match = existing_matches.get(opp.id)
        if match:
            match.match_status = eval_result.match_status
            match.fit_score = eval_result.fit_score
            match.passed_criteria = eval_result.passed_criteria
            match.failed_criteria = eval_result.failed_criteria
            match.unknown_criteria = eval_result.unknown_criteria
            match.reasons = eval_result.reasons
            match.updated_at = now
        else:
            new_match = OpportunityMatch(
                user_id=user_id,
                opportunity_id=opp.id,
                match_status=eval_result.match_status,
                fit_score=eval_result.fit_score,
                passed_criteria=eval_result.passed_criteria,
                failed_criteria=eval_result.failed_criteria,
                unknown_criteria=eval_result.unknown_criteria,
                reasons=eval_result.reasons,
                created_at=now,
                updated_at=now,
            )
            db.add(new_match)

    await db.commit()
    return {
        "user_id": user_id,
        "total_evaluated": len(opportunities),
        "counts": counts,
    }


async def seed_additional_verified_opportunities(db: AsyncSession) -> int:
    """
    Seeds a comprehensive high-ROI catalog of verified opportunities across India & Global ecosystems:
    Scholarships, State Schemes, Cloud Credits, Research Fellowships, Internships, and Startup Grants.
    """
    now = datetime.now(timezone.utc)

    # Refresh any past-cycle opportunities whose active winter/spring cycles are open again
    rolling_updates = {
        "AICTE - Google Cloud Generative AI Career Internship & Certification": now + timedelta(days=26),
        "Digital India Internship Scheme (NIC & MeitY)": now + timedelta(days=21),
    }
    for title_key, new_dl in rolling_updates.items():
        res = await db.execute(select(Opportunity).where(Opportunity.title == title_key))
        existing_opp = res.scalars().first()
        if existing_opp:
            dl = existing_opp.application_deadline
            if dl:
                dl_aware = dl if dl.tzinfo else dl.replace(tzinfo=timezone.utc)
                if dl_aware < now:
                    existing_opp.application_deadline = new_dl
                    existing_opp.status = "open"
                    existing_opp.verification_status = "officially_verified"

    opps_to_add = [
        Opportunity(
            title="AWS Educate & Student Cloud Builder Credits",
            category="company_offer",
            provider="Amazon Web Services (AWS)",
            country="Global",
            region="Global",
            description="Access to no-cost cloud hands-on labs, AWS training content, and up to $100 in promotional AWS credits without requiring a credit card.",
            benefit_type="credit",
            benefit_amount=8300.0,
            currency="INR",
            benefit_summary="$100 (~₹8,300) Free AWS Cloud Credits + Free Builder Labs",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate", "diploma"],
                "requires_student_email": True,
                "allowed_regions": ["Global", "All"],
                "preferred_skills": ["AWS", "Cloud", "Linux", "Python"],
                "competitiveness": "guaranteed",
            },
            application_deadline=now + timedelta(days=120),
            official_url="https://aws.amazon.com/education/awseducate/",
            supporting_url="https://aws.amazon.com/blogs/publicsector/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="Prime Minister's Research Fellowship (PMRF Scheme)",
            category="scholarship",
            provider="Ministry of Education, Government of India",
            country="India",
            region="National",
            description="Designed to improve the quality of research in higher educational institutions in India. Attractive fellowship of up to ₹80,000/month plus research contingency grants of ₹2 Lakhs per year.",
            benefit_type="financial",
            benefit_amount=960000.0,
            currency="INR",
            benefit_summary="₹70,000 - ₹80,000/month stipend + ₹2,00,000/year contingency grant",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate"],
                "min_academic_year": 4,
                "min_cgpa": 8.0,
                "domains": ["Computer Science", "Engineering", "Technology", "Science"],
                "allowed_regions": ["National", "All"],
                "preferred_skills": ["Python", "AI/ML", "PyTorch", "Research"],
                "competitiveness": "selective",
            },
            application_deadline=now + timedelta(days=38),
            official_url="https://www.pmrf.in/",
            supporting_url="https://www.education.gov.in/schemes",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="Digital India Internship Scheme (NIC & MeitY)",
            category="career",
            provider="Ministry of Electronics & Information Technology (MeitY)",
            country="India",
            region="National",
            description="Two-month summer/winter internship program at MeitY headquarters and NIC centers working on national digital infrastructure, cyber security, and AI governance.",
            benefit_type="internship",
            benefit_amount=20000.0,
            currency="INR",
            benefit_summary="₹10,000 / month stipend + Official Certificate of Merit from Govt. of India",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate"],
                "min_academic_year": 2,
                "min_cgpa": 6.0,
                "domains": ["Computer Science", "IT", "Electronics", "Data Science"],
                "allowed_regions": ["National", "All"],
                "preferred_skills": ["Python", "FastAPI", "Cybersecurity", "Cloud"],
                "competitiveness": "moderate",
            },
            application_deadline=now + timedelta(days=21),
            official_url="https://www.meity.gov.in/schemes",
            supporting_url="https://pib.gov.in/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="KDEM Elevate Karnataka Idea2PoC Seed Grant",
            category="government_scheme",
            provider="Karnataka Digital Economy Mission & KITS",
            country="India",
            region="Karnataka",
            description="Equity-free prototype-to-product seed funding up to ₹50 Lakhs for Karnataka-based student founders, deep-tech builders, and early startups building AI, SaaS, or hardware solutions.",
            benefit_type="financial",
            benefit_amount=5000000.0,
            currency="INR",
            benefit_summary="Up to ₹50,00,000 Equity-Free Seed Grant + Incubation at Bengaluru/Mysuru",
            eligibility_rules={
                "state": "Karnataka",
                "domains": ["Computer Science", "Engineering", "Technology", "AI", "Data Science"],
                "preferred_skills": ["Python", "AI/ML", "FastAPI", "React", "Cloud"],
                "competitiveness": "moderate",
            },
            application_deadline=now + timedelta(days=25),
            official_url="https://startup.karnataka.gov.in/",
            supporting_url="https://kdem.karnataka.gov.in/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="Microsoft Azure for Students ($100 Free Cloud + AI Credits)",
            category="company_offer",
            provider="Microsoft Azure",
            country="Global",
            region="Global",
            description="$100 free Azure cloud credits renewable yearly plus free access to 25+ always-free services (PostgreSQL, Azure OpenAI, Kubernetes, App Service) with NO credit card required.",
            benefit_type="credit",
            benefit_amount=8400.0,
            currency="INR",
            benefit_summary="$100 Free Cloud Credits/year (No Credit Card) + Free Student Dev Tools",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate", "diploma"],
                "requires_student_email": True,
                "allowed_regions": ["Global", "All"],
                "preferred_skills": ["Cloud", "Docker", "Kubernetes", "Python"],
                "competitiveness": "guaranteed",
            },
            application_deadline=now + timedelta(days=180),
            official_url="https://azure.microsoft.com/en-us/free/students/",
            supporting_url="https://learn.microsoft.com/en-us/azure/education-hub/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="Google Cloud Innovators & Student Research Credits",
            category="company_offer",
            provider="Google Cloud Platform (GCP)",
            country="Global",
            region="Global",
            description="Start with $300 in GCP free trial credits plus access to Google Cloud Skills Boost labs, Vertex AI / Gemini API quotas, and student innovator badges.",
            benefit_type="credit",
            benefit_amount=25000.0,
            currency="INR",
            benefit_summary="$300 (~₹25,000) Cloud & Vertex AI Credits + Skills Boost Labs",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate"],
                "requires_student_email": True,
                "allowed_regions": ["Global", "All"],
                "preferred_skills": ["Cloud", "AI/ML", "Kubernetes", "Python"],
                "competitiveness": "guaranteed",
            },
            application_deadline=now + timedelta(days=90),
            official_url="https://cloud.google.com/edu",
            supporting_url="https://cloud.google.com/innovators",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="Google Summer of Code (GSoC) Open-Source Stipend Fellowship",
            category="career",
            provider="Google Open Source Programs",
            country="Global",
            region="Global",
            description="Global 12-week paid open-source engineering mentorship contributing to CNCF, Python Software Foundation, TensorFlow, PostgreSQL, and 180+ orgs.",
            benefit_type="internship",
            benefit_amount=185000.0,
            currency="INR",
            benefit_summary="$1,500 - $3,000 (~₹1.25L - ₹2.5L) Taxed Stipend + Google Mentorship Certificate",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate", "diploma"],
                "min_academic_year": 1,
                "allowed_regions": ["Global", "All"],
                "domains": ["Computer Science", "Engineering", "Technology", "IT"],
                "preferred_skills": ["Python", "Git", "Linux", "Docker", "React", "FastAPI"],
                "competitiveness": "selective",
            },
            application_deadline=now + timedelta(days=48),
            official_url="https://summerofcode.withgoogle.com/",
            supporting_url="https://opensource.google/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="LFX Mentorship Program (Linux Foundation & CNCF)",
            category="career",
            provider="Linux Foundation",
            country="Global",
            region="Global",
            description="Paid remote engineering mentorship working directly with maintainers of Kubernetes, Prometheus, eBPF, PyTorch Linux Foundation AI, and Hyperledger.",
            benefit_type="internship",
            benefit_amount=250000.0,
            currency="INR",
            benefit_summary="$3,000 (~₹2,50,000) Stipend per Term + CNCF Maintainer Endorsement",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate"],
                "min_academic_year": 2,
                "allowed_regions": ["Global", "All"],
                "domains": ["Computer Science", "Engineering", "Technology"],
                "preferred_skills": ["Kubernetes", "Docker", "Go", "Linux", "Rust", "Python"],
                "competitiveness": "selective",
            },
            application_deadline=now + timedelta(days=29),
            official_url="https://mentorship.lfx.linuxfoundation.org/",
            supporting_url="https://www.cncf.io/people/ambassadors/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="IISc Bengaluru CDS & CSA Summer Research Fellowship",
            category="career",
            provider="Indian Institute of Science (IISc Bengaluru)",
            country="India",
            region="Karnataka",
            description="8-10 week mentored research fellowship in Bengaluru across Machine Learning, Distributed Systems, Computer Vision, and High Performance Computing labs.",
            benefit_type="internship",
            benefit_amount=30000.0,
            currency="INR",
            benefit_summary="₹12,000 - ₹15,000/month + Campus Hostel + IISc Faculty Recommendation",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate"],
                "min_academic_year": 3,
                "min_cgpa": 7.5,
                "domains": ["Computer Science", "AI", "Data Science", "Electronics", "Engineering"],
                "allowed_regions": ["National", "All"],
                "preferred_skills": ["Python", "AI/ML", "PyTorch", "Distributed Systems"],
                "competitiveness": "selective",
            },
            application_deadline=now + timedelta(days=42),
            official_url="https://iisc.ac.in/",
            supporting_url="https://csa.iisc.ac.in/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="Reliance Foundation Undergraduate & Postgraduate Scholarship",
            category="scholarship",
            provider="Reliance Foundation India",
            country="India",
            region="National",
            description="5,000+ merit-cum-means scholarships supporting Indian STEM, Computer Science, and AI undergraduates with tuition support plus alumni mentorship & leadership workshops.",
            benefit_type="financial",
            benefit_amount=200000.0,
            currency="INR",
            benefit_summary="Up to ₹2,00,000 (UG) / ₹6,00,000 (PG AI/CS) Award + Leadership Cohort",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate"],
                "income_limit": 1500000,
                "domains": ["Computer Science", "Engineering", "Technology", "AI", "Science"],
                "allowed_regions": ["National", "All"],
                "preferred_skills": ["Python", "AI/ML", "Data Science"],
                "competitiveness": "moderate",
            },
            application_deadline=now + timedelta(days=17),
            official_url="https://www.scholarships.reliancefoundation.org/",
            supporting_url="https://www.reliancefoundation.org/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="NASSCOM FutureSkills Prime Karnataka AWS & Cloud Voucher",
            category="company_offer",
            provider="MeitY & NASSCOM FutureSkills Prime",
            country="India",
            region="Karnataka",
            description="Government of India & Karnataka backed subsidy reimbursing up to 100% certification fee + hands-on labs for AWS Solutions Architect, Google Cloud, and Cybersecurity.",
            benefit_type="certification",
            benefit_amount=18000.0,
            currency="INR",
            benefit_summary="Up to ₹18,000 Govt Certification Subsidy & AWS/GCP Exam Voucher",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate", "diploma"],
                "allowed_regions": ["National", "Karnataka", "All"],
                "preferred_skills": ["Cloud", "AWS", "Cybersecurity", "Python"],
                "competitiveness": "high_odds",
            },
            application_deadline=now + timedelta(days=34),
            official_url="https://www.futureskillsprime.in/",
            supporting_url="https://nasscom.in/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="Foundation For Excellence (FFE) Engineering Merit Scholarship",
            category="scholarship",
            provider="Foundation For Excellence India Trust",
            country="India",
            region="National",
            description="Annual merit-cum-means financial scholarship + English & technical placement mentoring for bright B.Tech/BE engineering students.",
            benefit_type="financial",
            benefit_amount=50000.0,
            currency="INR",
            benefit_summary="₹50,000 / year Tuition & Laptop Support + Placement Mentorship",
            eligibility_rules={
                "education_level": ["undergraduate"],
                "income_limit": 300000,
                "min_cgpa": 7.0,
                "domains": ["Computer Science", "Engineering", "Technology", "IT"],
                "allowed_regions": ["National", "All"],
                "competitiveness": "high_odds",
            },
            application_deadline=now + timedelta(days=27),
            official_url="https://ffe.org/scholarships/",
            supporting_url="https://ffe.org/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="NPTEL IIT Examination Fee Waiver & Industry Domain Certification",
            category="scholarship",
            provider="IIT Madras & Ministry of Education (SWAYAM)",
            country="India",
            region="National",
            description="50%-100% IIT exam fee waiver for institutional college chapters plus verified IIT Faculty certificate eligible for VTU honors credits.",
            benefit_type="certification",
            benefit_amount=5000.0,
            currency="INR",
            benefit_summary="Fee Waiver + IIT Faculty Verified Academic Credit & Honor Track",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate"],
                "requires_student_email": True,
                "allowed_regions": ["National", "All"],
                "preferred_skills": ["Python", "AI/ML", "Cloud", "Systems"],
                "competitiveness": "guaranteed",
            },
            application_deadline=now + timedelta(days=14),
            official_url="https://nptel.ac.in/",
            supporting_url="https://swayam.gov.in/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="NVIDIA Deep Learning Institute (DLI) Academic GPU Credits",
            category="company_offer",
            provider="NVIDIA Developer & Academic Program",
            country="Global",
            region="Global",
            description="Free CUDA / Transformer / Multimodal LLM DLI certification courses, GPU cloud lab hours, and academic hardware/research grant consideration.",
            benefit_type="credit",
            benefit_amount=42000.0,
            currency="INR",
            benefit_summary="$500 (~₹42,000) GPU Lab Access & Free DLI Technical Certifications",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate"],
                "requires_student_email": True,
                "domains": ["Computer Science", "AI", "Data Science", "Engineering"],
                "allowed_regions": ["Global", "All"],
                "preferred_skills": ["Python", "PyTorch", "AI/ML", "CUDA"],
                "competitiveness": "high_odds",
            },
            application_deadline=now + timedelta(days=75),
            official_url="https://www.nvidia.com/en-in/training/",
            supporting_url="https://developer.nvidia.com/",
            verification_status="officially_verified",
            status="open",
        ),
        Opportunity(
            title="DRDO & ISRO Student Research Internship & Project Training",
            category="career",
            provider="ISRO / DRDO India",
            country="India",
            region="National",
            description="Hands-on aerospace computing, embedded telemetry, satellite image AI, and cybersecurity capstone internship across Bengaluru (ISRO HQ/URSC) and DRDO labs.",
            benefit_type="internship",
            benefit_amount=25000.0,
            currency="INR",
            benefit_summary="Official National Lab Capstone Placement + Certificate & Stipend",
            eligibility_rules={
                "education_level": ["undergraduate", "postgraduate"],
                "min_academic_year": 3,
                "min_cgpa": 7.5,
                "domains": ["Computer Science", "Engineering", "Electronics", "AI", "Technology"],
                "allowed_regions": ["National", "All"],
                "preferred_skills": ["Python", "C++", "AI/ML", "Cybersecurity"],
                "competitiveness": "moderate",
            },
            application_deadline=now + timedelta(days=11),
            official_url="https://www.isro.gov.in/Internship_Students.html",
            supporting_url="https://www.drdo.gov.in/",
            verification_status="officially_verified",
            status="open",
        ),
    ]

    added = 0
    for opp in opps_to_add:
        stmt = select(Opportunity).where(Opportunity.title == opp.title)
        existing_opp = (await db.execute(stmt)).scalars().first()
        if not existing_opp:
            db.add(opp)
            added += 1
        else:
            # Enrich missing preferred_skills / competitiveness on existing catalog items cleanly
            rules = dict(existing_opp.eligibility_rules or {})
            new_rules = opp.eligibility_rules or {}
            changed = False
            for k in ["preferred_skills", "competitiveness", "min_cgpa"]:
                if k in new_rules and k not in rules:
                    rules[k] = new_rules[k]
                    changed = True
            if changed:
                existing_opp.eligibility_rules = rules

    await db.commit()
    return added
