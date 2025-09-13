# ai_extractor

from typing import Dict, Any

class AIExtractor:
    def __init__(self, provider: str = "none", **kwargs):
        self.provider = provider
        self.kwargs = kwargs

    def extract(self, block_text: str) -> Dict[str, Any]:
        # 추후 OpenAI / 로컬 LLM 연동 지점
        if self.provider == "none":
            return {}
        return {}
