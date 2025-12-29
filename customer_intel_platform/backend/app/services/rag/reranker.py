from app.core.intelligence.gateway import llm_gateway
from app.core.config import settings
import litellm

class Reranker:
    async def rerank(self, query: str, documents: list[dict], top_k: int = 5) -> list[dict]:
        """
        Uses LLM to re-score documents based on relevance to query.
        """
        if not documents:
            return []

        # Prepare context for the LLM
        doc_list = "\n".join([f"ID {i}: {d['content'][:200]}..." for i, d in enumerate(documents)])
        
        prompt = f"""
        You are a search ranking expert.
        Query: {query}
        
        Documents:
        {doc_list}
        
        Return the IDs of the {top_k} most relevant documents as a JSON list of integers.
        Example: [0, 4, 1]
        """
        
        try:
            response = await litellm.acompletion(
                model="gpt-4o-mini", # Use cheap model for reranking
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"} 
            )
            
            import json
            content = response.choices[0].message.content
            indices = json.loads(content).get("ids", []) # Assuming LLM follows instruction
            
            # Map back to documents
            reranked = [documents[i] for i in indices if i < len(documents)]
            
            # Fallback: if LLM fails to return valid IDs, return original top_k
            return reranked if reranked else documents[:top_k]
            
        except Exception:
            return documents[:top_k]

reranker = Reranker()