import pytest
from app.core.sanitization.pii import sanitizer
from app.worker.tasks import process_feedback_task
from unittest.mock import patch, MagicMock

def test_pii_sanitizer():
    raw = "Contact me at john.doe@example.com or 555-0199."
    clean = sanitizer.sanitize(raw)
    
    assert "john.doe@example.com" not in clean
    assert "<EMAIL_REDACTED>" in clean
    assert "555-0199" not in clean
    assert "<PHONE_REDACTED>" in clean

@patch("app.worker.tasks._save_feedback_async")
def test_worker_task_flow(mock_save):
    # Mock DB interaction so we don't need a real DB for unit testing logic
    mock_save.return_value = "uuid-123"
    
    # Run task directly (synchronously) bypassing Celery broker
    result = process_feedback_task(
        tenant_id="tenant-1",
        source="email",
        raw_content="My email is test@test.com",
        metadata={}
    )
    
    # Verify Sanitization happened before Save
    # The mock should have been called with CLEANED text
    args = mock_save.call_args[1]
    assert "<EMAIL_REDACTED>" in args["content"]
    assert result["status"] == "success"