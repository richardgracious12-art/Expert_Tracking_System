from datetime import date as Date
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.integrations.supabase import get_supabase_context
from app.ai.categorization import train_and_predict

router = APIRouter(prefix="/ai/categorization", tags=["AI categorization"])

class PredictionInput(BaseModel):
    description: str = Field(min_length=1, max_length=500)
    merchant: str | None = Field(default=None, max_length=200)
    transaction_type: str = Field(default="expense", pattern="^(income|expense)$")

class FeedbackInput(PredictionInput):
    predicted_category_id: str | None = None
    corrected_category_id: str = Field(min_length=1)
    amount: float | None = Field(default=None, gt=0)

@router.post("/predict")
def predict_category(data: PredictionInput, ctx=Depends(get_supabase_context)):
    user, client = ctx
    category_rows = client.select("categories", {"select": "id,name,type", "or": f"(user_id.eq.{user.id},user_id.is.null)"})
    categories = [c for c in category_rows if c.get("type") in (data.transaction_type, "both") and c.get("is_active", True)]
    if not categories:
        raise HTTPException(400, "Create an active category before requesting an AI suggestion")
    history = client.select("transactions", {"select": "description,merchant,category_id", "user_id": f"eq.{user.id}", "type": f"eq.{data.transaction_type}", "category_id": "not.is.null", "order": "created_at.desc", "limit": "500"})
    try:
        feedback_rows = client.select("transaction_category_feedback", {"select": "description,merchant,corrected_category_id", "user_id": f"eq.{user.id}", "transaction_type": f"eq.{data.transaction_type}", "order": "created_at.desc", "limit": "500"})
    except HTTPException:
        # Prediction remains available if the optional feedback migration has not
        # yet been applied; the feedback endpoint below explains that prerequisite.
        feedback_rows = []
    history.extend({"description": row.get("description"), "merchant": row.get("merchant"), "category_id": row.get("corrected_category_id")} for row in feedback_rows)
    try:
        result = train_and_predict(categories, data.description, data.merchant, history)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {**result, "transaction_type": data.transaction_type, "personalisation": "current-user-labelled-transactions-only"}

@router.post("/feedback", status_code=201)
def save_feedback(data: FeedbackInput, ctx=Depends(get_supabase_context)):
    user, client = ctx
    categories = client.select("categories", {"select": "id,type", "id": f"eq.{data.corrected_category_id}", "or": f"(user_id.eq.{user.id},user_id.is.null)", "limit": "1"})
    if not categories or categories[0].get("type") not in (data.transaction_type, "both"):
        raise HTTPException(400, "Corrected category is not available for this transaction type")
    record = {
        "user_id": user.id,
        "description": data.description,
        "merchant": data.merchant,
        "transaction_type": data.transaction_type,
        "predicted_category_id": data.predicted_category_id,
        "corrected_category_id": data.corrected_category_id,
        "amount_minor": int(round(data.amount * 100)) if data.amount is not None else None,
    }
    try:
        rows = client.insert("transaction_category_feedback", record)
    except HTTPException as exc:
        raise HTTPException(503, "Apply the Phase 8 transaction_category_feedback migration before saving AI corrections") from exc
    if not rows:
        raise HTTPException(502, "Feedback could not be saved")
    return {"id": rows[0]["id"], "message": "Correction saved and will be available as a labelled example for future predictions."}
