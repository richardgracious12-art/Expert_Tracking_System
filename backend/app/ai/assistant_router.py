from datetime import date as Date, timedelta
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from app.integrations.supabase import get_supabase_context
from app.ai.assistant import generate_gemini_answer

router = APIRouter(prefix="/ai/assistant", tags=["Personal financial assistant"])


class ChatMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    text: str = Field(min_length=1, max_length=2000)


class AssistantQuestion(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=10)


@router.post("/chat")
async def chat(data: AssistantQuestion, ctx=Depends(get_supabase_context)):
    user, client = ctx
    today = Date.today()
    rows = client.select("transactions", {
        "select": "date,amount_minor,type,currency,merchant,description,category_id",
        "user_id": f"eq.{user.id}",
        "date": f"gte.{(today-timedelta(days=365)).isoformat()}",
        "order": "date.asc",
        "limit": "5000",
    })

    # Read only the signed-in user's own budgets and goals. RLS remains an
    # additional protection; no write operation is performed by the assistant.
    budgets = client.select("budgets", {
        "select": "name,category_id,amount_minor,currency,period,start_date,end_date",
        "user_id": f"eq.{user.id}",
        "limit": "200",
    })
    goals = client.select("goals", {
        "select": "title,target_amount_minor,current_amount_minor,currency,target_date",
        "user_id": f"eq.{user.id}",
        "limit": "100",
    })

    category_ids = sorted({str(r.get("category_id")) for r in rows if r.get("category_id")} | {str(b.get("category_id")) for b in budgets if b.get("category_id")})
    category_names = {}
    if category_ids:
        categories = client.select("categories", {
            "select": "id,name",
            "id": "in.(" + ",".join(category_ids) + ")",
            "or": f"(user_id.eq.{user.id},user_id.is.null)",
        })
        category_names = {str(c["id"]): c.get("name") for c in categories}
    for row in rows:
        row["category_name"] = category_names.get(str(row.get("category_id")), "Uncategorised")
    for budget in budgets:
        budget["category_name"] = category_names.get(str(budget.get("category_id")), "All categories") if budget.get("category_id") else "All categories"

    return await generate_gemini_answer(
        data.question,
        rows,
        [message.model_dump() for message in data.history],
        today,
        budgets,
        goals,
    )
