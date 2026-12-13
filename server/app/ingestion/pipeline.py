import asyncio
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database.models import Source, SourceRun, Article, UserProfile, UserInterest
from app.ingestion.rss_fetcher import RSSFetcher
from app.processing.cleaner import normalize_url, normalize_title, extract_clean_article, is_english_content
from app.processing.deduplicator import check_url_exists, find_or_create_cluster
from app.news_engine.summarizer import HybridSummarizer
from app.news_engine.relevance import calculate_relevance_score


def classify_article_topic(title: str, content: str, source_category: str, source_name: str) -> str:
    """Map an article cleanly to the platform's canonical Intelligence topic taxonomy."""
    corpus = f"{title} {content[:400]} {source_name}".lower()

    if any(k in corpus for k in ["karnataka", "bengaluru", "bangalore", "vtu", "kdem", "mysuru"]):
        return "Karnataka & Growth"
    if any(k in corpus for k in ["cve", "cybersecurity", "vulnerability", "zero-day", "ransomware", "encryption", "security"]):
        return "Cybersecurity"
    if any(k in corpus for k in ["grant", "seed round", "venture", "startup", "y combinator", "funding", "series a", "series b", "inc42", "yourstory"]):
        return "Startups & Grants"
    if any(k in corpus for k in ["semiconductor", "policy", "meity", "regulation", "government", "antitrust", "ministry", "gdp", "tariffs", "pib"]):
        return "Technology Policy"
    if any(k in corpus for k in ["kubernetes", "docker", "aws", "azure", "cloud", "vercel", "next.js", "cloudflare", "devops", "ebpf", "infra"]):
        return "Cloud & DevOps"
    if any(k in corpus for k in ["open source", "open-source", "github", "git ", "compiler", "rust", "linux", "hacker news"]):
        return "Open Source & Tools"
    if any(k in corpus for k in ["ai", "llm", "gpt", "claude", "gemini", "openai", "deepmind", "hugging face", "model", "neural", "agent", "machine learning"]):
        return "Artificial Intelligence"
    if source_category == "business_macro":
        return "Global Business"
    if source_category == "karnataka_portal":
        return "Karnataka & Growth"
    if source_category == "government_scheme":
        return "Technology Policy"
    if source_category == "venture_grants":
        return "Startups & Grants"
    if source_category == "tech_blog":
        return "Cloud & DevOps"
    return "Artificial Intelligence"


class IngestionPipeline:
    def __init__(self):
        self.fetcher = RSSFetcher(timeout_seconds=10.0)
        self.summarizer = HybridSummarizer()

    async def run_all_sources(self, db: AsyncSession, max_items_per_source: int = 5) -> Dict[str, Any]:
        """
        Run ingestion across all enabled sources with feed URLs.
        Fetches RSS feeds concurrently with bounded concurrency (asyncio.Semaphore) and writes
        cleanly to the database with strict error isolation per source.
        """
        stmt = select(Source).where(Source.enabled == True, Source.feed_url != None)
        sources = (await db.execute(stmt)).scalars().all()

        # Load profile context for relevance
        profile_stmt = select(UserProfile)
        profile = (await db.execute(profile_stmt)).scalars().first()
        user_skills = profile.skills if profile and profile.skills else ["Python", "AI", "Cloud"]

        interests_stmt = select(UserInterest)
        interests_rows = (await db.execute(interests_stmt)).scalars().all()
        user_interests = [{"topic": i.topic, "weight": i.weight} for i in interests_rows]

        # Fetch all feeds concurrently outside DB lock
        semaphore = asyncio.Semaphore(6)

        async def _fetch_one(src: Source) -> Tuple[Source, List[Dict[str, Any]], str | None, int]:
            start = time.time()
            async with semaphore:
                try:
                    if not src.feed_url:
                        return src, [], "No feed URL specified", 0
                    items = await self.fetcher.fetch_feed(src.feed_url)
                    return src, items, None, int((time.time() - start) * 1000)
                except Exception as exc:
                    return src, [], str(exc), int((time.time() - start) * 1000)

        fetched_results = await asyncio.gather(*[_fetch_one(s) for s in sources])

        summary_metrics = {
            "sources_processed": len(sources),
            "total_new_articles": 0,
            "failed_sources": 0,
            "details": [],
        }

        for source, entries, fetch_err, fetch_ms in fetched_results:
            source_detail = await self.process_source_entries(
                db=db,
                source=source,
                entries=entries,
                fetch_error=fetch_err,
                fetch_duration_ms=fetch_ms,
                user_interests=user_interests,
                user_skills=user_skills,
                max_items=max_items_per_source,
            )
            summary_metrics["details"].append(source_detail)
            summary_metrics["total_new_articles"] += source_detail["new_items"]
            if source_detail["status"] == "error":
                summary_metrics["failed_sources"] += 1

        return summary_metrics

    async def process_source(
        self,
        db: AsyncSession,
        source: Source,
        user_interests: List[Dict[str, float]],
        user_skills: List[str],
        max_items: int = 5,
    ) -> Dict[str, Any]:
        """Process a single source independently (backward-compatible entry point)."""
        start_time = time.time()
        entries: List[Dict[str, Any]] = []
        fetch_err = None
        try:
            if not source.feed_url:
                raise ValueError("No feed URL specified")
            entries = await self.fetcher.fetch_feed(source.feed_url)
        except Exception as e:
            fetch_err = str(e)
        duration_ms = int((time.time() - start_time) * 1000)
        return await self.process_source_entries(
            db=db,
            source=source,
            entries=entries,
            fetch_error=fetch_err,
            fetch_duration_ms=duration_ms,
            user_interests=user_interests,
            user_skills=user_skills,
            max_items=max_items,
        )

    async def process_source_entries(
        self,
        db: AsyncSession,
        source: Source,
        entries: List[Dict[str, Any]],
        fetch_error: str | None,
        fetch_duration_ms: int,
        user_interests: List[Dict[str, float]],
        user_skills: List[str],
        max_items: int = 5,
    ) -> Dict[str, Any]:
        """Filter, deduplicate, summarize, score, and persist fetched entries for a source."""
        start_time = time.time()
        new_items = 0
        error_msg = fetch_error
        status = "error" if fetch_error else "success"

        try:
            if not fetch_error:
                candidates = []
                for entry in entries:
                    clean_url = normalize_url(entry["url"])
                    clean_title = normalize_title(entry["title"])
                    if not clean_url or not clean_title:
                        continue
                    if not is_english_content(clean_title):
                        continue
                    if await check_url_exists(db, clean_url):
                        continue
                    candidates.append((entry, clean_url, clean_title))
                    if len(candidates) >= max_items:
                        break

                # Fetch missing article bodies concurrently (only if summary is short)
                async def _extract(entry, clean_url):
                    raw_sum = entry.get("raw_summary", "") or ""
                    if len(raw_sum.strip()) >= 220:
                        return await extract_clean_article(url="", fallback_text=raw_sum)
                    return await extract_clean_article(url=clean_url, fallback_text=raw_sum)

                extracted_texts = await asyncio.gather(*[_extract(e, u) for e, u, _ in candidates])

                for (entry, clean_url, clean_title), clean_content in zip(candidates, extracted_texts):
                    if clean_content and not is_english_content(clean_content[:300]):
                        continue

                    topic = classify_article_topic(
                        title=clean_title,
                        content=clean_content or "",
                        source_category=source.category or "",
                        source_name=source.name or "",
                    )
                    cluster_id = await find_or_create_cluster(db, clean_title, topic)

                    summary_res = await self.summarizer.summarize(
                        title=clean_title,
                        content=clean_content or clean_title,
                    )

                    relevance = calculate_relevance_score(
                        title=clean_title,
                        content=clean_content or "",
                        published_at=entry.get("published_at"),
                        source_trust_level=source.trust_level,
                        user_interests=user_interests,
                        user_skills=user_skills,
                    )

                    article = Article(
                        source_id=source.id,
                        cluster_id=cluster_id,
                        title=clean_title,
                        canonical_url=clean_url,
                        author=entry.get("author"),
                        published_at=entry.get("published_at"),
                        raw_content=clean_content[:1500] if clean_content else None,
                        clean_content=clean_content[:1500] if clean_content else None,
                        summary_bullets=summary_res.summary_bullets,
                        personal_impact=summary_res.personal_impact,
                        practical_actions=summary_res.practical_actions,
                        topic=topic,
                        relevance_score=relevance,
                        quality_score=0.88,
                        is_verified=True,
                    )
                    db.add(article)
                    new_items += 1

                source.last_fetched_at = datetime.now(timezone.utc)
                source.last_status = "success"
                source.failure_count = 0
            else:
                source.last_status = "error"
                source.failure_count += 1

        except Exception as e:
            status = "error"
            error_msg = str(e)
            source.last_status = "error"
            source.failure_count += 1

        duration_ms = fetch_duration_ms + int((time.time() - start_time) * 1000)

        run = SourceRun(
            source_id=source.id,
            status=status,
            items_found=len(entries),
            items_created=new_items,
            error_message=error_msg,
            duration_ms=duration_ms,
        )
        db.add(run)
        await db.commit()

        return {
            "source_id": source.id,
            "source_name": source.name,
            "status": status,
            "new_items": new_items,
            "duration_ms": duration_ms,
            "error": error_msg,
        }
