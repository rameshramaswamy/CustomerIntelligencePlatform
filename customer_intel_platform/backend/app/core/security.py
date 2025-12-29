from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from app.core.config import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

async def get_current_user_tenant(token: str = Depends(oauth2_scheme)) -> dict:
    """
    Decodes JWT, validates signature, and extracts tenant_id.
    Structure assumed: { "sub": "user_123", "tenant_id": "uuid..." }
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        tenant_id: str = payload.get("tenant_id")
        user_id: str = payload.get("sub")
        
        if not tenant_id or not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")
            
        return {"user_id": user_id, "tenant_id": tenant_id}
        
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )