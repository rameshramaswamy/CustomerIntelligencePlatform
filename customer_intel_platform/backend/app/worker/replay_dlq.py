from celery import Celery
from app.core.config import settings

app = Celery("inspector", broker=settings.CELERY_BROKER_URL)

def replay_dlq():
    """
    Moves messages from 'dead_letter' back to 'default' for retry.
    Usage: python -m app.worker.replay_dlq
    """
    with app.connection() as conn:
        dlq = conn.SimpleQueue("dead_letter")
        default_q = conn.SimpleQueue("default")
        
        count = 0
        while True:
            try:
                # Non-blocking fetch
                msg = dlq.get(block=False)
                
                # Acknowledge removal from DLQ
                msg.ack()
                
                # Re-publish to default queue
                default_q.put(msg.payload)
                count += 1
                print(f"Replayed message: {msg.headers.get('id')}")
                
            except Exception:
                break
                
        print(f"✅ Replayed {count} messages from Dead Letter Queue.")

if __name__ == "__main__":
    replay_dlq()