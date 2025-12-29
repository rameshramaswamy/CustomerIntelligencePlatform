import pytest
from app.core.intelligence.pipeline import pipeline
from unittest.mock import patch

def test_intelligence_pipeline_integration():
    """
    Test that inputs text and outputs vector + tags.
    Mocks the expensive LLM calls.
    """
    fake_text = "The login page is too slow and I hate the colors."
    
    with patch("app.core.intelligence.gateway.llm_gateway.classify_text") as mock_classify:
        with patch("app.core.intelligence.gateway.llm_gateway.get_embedding") as mock_embed:
            
            # Setup Mocks
            mock_classify.return_value = {
                "category": "Usability",
                "sentiment_score": -0.8,
                "urgency": "Medium"
            }
            mock_embed.return_value = [0.1] * 1536
            
            # Run Pipeline
            result = pipeline.process(fake_text)
            
            assert "embedding" in result
            assert len(result["embedding"]) == 1536
            assert result["metadata"]["category"] == "Usability"
            assert result["metadata"]["sentiment_score"] == -0.8