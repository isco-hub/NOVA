from typing import Optional, List
from app.core.config import settings
from app.core.logging import logger


class AIService:
    def __init__(self):
        self.client = None
        if settings.OPENAI_API_KEY:
            try:
                from openai import AsyncOpenAI
                self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI client: {e}")

    async def get_chat_response(self, message: str, context: Optional[List[dict]] = None) -> str:
        if not self.client:
            return "AI chat is not available. Please configure OPENAI_API_KEY."
        try:
            messages = [{"role": "system", "content": "You are a helpful shopping assistant for NOVA e-commerce platform."}]
            if context:
                messages.extend(context)
            messages.append({"role": "user", "content": message})
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini", messages=messages, max_tokens=500,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"AI chat error: {e}")
            return "Sorry, I encountered an error processing your request."

    async def generate_product_description(self, name: str, category: str, features: List[str]) -> str:
        if not self.client:
            return f"Product: {name}"
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{
                    "role": "user",
                    "content": f"Write a compelling product description for '{name}' in category '{category}'. Features: {', '.join(features)}",
                }],
                max_tokens=300,
            )
            return response.choices[0].message.content or ""
        except Exception:
            return f"Product: {name}"

    async def summarize_reviews(self, reviews: List[str]) -> str:
        if not self.client or not reviews:
            return ""
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{
                    "role": "user",
                    "content": f"Summarize the following product reviews in 2-3 sentences: {' '.join(reviews)}",
                }],
                max_tokens=200,
            )
            return response.choices[0].message.content or ""
        except Exception:
            return ""

    async def detect_fraud(self, order_data: dict) -> dict:
        risk_score = 0
        reasons = []
        if order_data.get("amount", 0) > 10000:
            risk_score += 30
            reasons.append("High order amount")
        if order_data.get("is_new_user", False):
            risk_score += 20
            reasons.append("New user")
        if order_data.get("shipping_country") != order_data.get("billing_country"):
            risk_score += 15
            reasons.append("Shipping/billing country mismatch")
        return {"risk_score": risk_score, "is_fraudulent": risk_score > 50, "reasons": reasons}

    async def get_product_recommendations(self, user_id: str, product_ids: List[str], limit: int = 10) -> List[str]:
        return product_ids[:limit]

    async def optimize_price(self, product_id: str, base_price: float, demand_score: float) -> float:
        if demand_score > 0.8:
            return round(base_price * 1.15, 2)
        elif demand_score > 0.6:
            return round(base_price * 1.05, 2)
        elif demand_score < 0.3:
            return round(base_price * 0.9, 2)
        return base_price


ai_service = AIService()
