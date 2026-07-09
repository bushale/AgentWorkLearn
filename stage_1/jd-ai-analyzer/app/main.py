import logging

from fastapi import Depends, FastAPI, HTTPException

from app.logging_config import configure_logging
from app.prompt_loader import PromptNotFoundError
from app.schemas import AnalyzeJDRequest, AnalyzeJDResponse
from app.services import AnalysisError, AnalysisService


configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title="jd-ai-analyzer",
    description="AI 实习求职场景的招聘 JD 结构化分析服务",
    version="0.1.0",
)


def get_analysis_service() -> AnalysisService:
    return AnalysisService()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze-jd", response_model=AnalyzeJDResponse)
def analyze_jd(
    request: AnalyzeJDRequest,
    service: AnalysisService = Depends(get_analysis_service),
) -> AnalyzeJDResponse:
    try:
        return service.analyze_jd(
            text=request.text,
            prompt_version=request.prompt_version,
        )
    except PromptNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AnalysisError as exc:
        logger.warning("JD analysis failed: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="LLM 输出无法解析或不符合 JDAnalysis schema，已重试一次。",
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected JD analysis error")
        raise HTTPException(status_code=500, detail="Internal server error") from exc
