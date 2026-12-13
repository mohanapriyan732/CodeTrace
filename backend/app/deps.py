from functools import lru_cache

from fastapi import Depends

from app.config import get_settings
from app.db import Database
from app.services.ai_provider_manager import AIProviderManager
from app.services.answer_evaluator import AnswerEvaluatorService
from app.services.gemini_client import GeminiClient
from app.services.rag_service import RAGService
from app.services.review_service import SpacedRepetitionService
from app.services.storage_service import LocalStorage, SupabaseStorage
from app.services.study_evaluator import StudyEvaluatorService
from app.services.study_generator import StudyGeneratorService
from app.services.topic_service import TopicExtractionService
from app.services.viva_generator import VivaGeneratorService


@lru_cache
def get_db() -> Database:
    return Database()


def get_gemini_client() -> GeminiClient:
    return GeminiClient()


@lru_cache
def get_ai_provider_manager() -> AIProviderManager:
    return AIProviderManager(gemini_client=get_gemini_client())


def get_rag_service() -> RAGService:
    return RAGService(gemini_client=get_gemini_client())


def get_viva_generator() -> VivaGeneratorService:
    return VivaGeneratorService(gemini_client=get_ai_provider_manager())


def get_answer_evaluator() -> AnswerEvaluatorService:
    return AnswerEvaluatorService(gemini_client=get_ai_provider_manager())


def get_topic_service() -> TopicExtractionService:
    return TopicExtractionService(gemini_client=get_ai_provider_manager())


def get_study_generator() -> StudyGeneratorService:
    return StudyGeneratorService(gemini_client=get_ai_provider_manager())


def get_study_evaluator() -> StudyEvaluatorService:
    return StudyEvaluatorService(gemini_client=get_ai_provider_manager())


def get_review_service(db: Database = Depends(get_db)) -> SpacedRepetitionService:
    return SpacedRepetitionService(db=db)


@lru_cache
def get_storage_service():
    settings = get_settings()
    if settings.supabase_storage_configured:
        return SupabaseStorage(
            url=settings.supabase_url,
            service_role_key=settings.supabase_service_role_key,
            bucket=settings.supabase_storage_bucket,
            timeout_seconds=settings.supabase_timeout_seconds,
        )
    return LocalStorage(settings.upload_dir)
