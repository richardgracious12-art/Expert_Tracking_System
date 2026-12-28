"""Explainable, per-user transaction category suggestions using TF-IDF + Logistic Regression.

The model is trained at request time from a small, labelled starter corpus plus the
current user's own categorised transactions. No user's transaction text is shared
with or used to train another user's model.
"""
from __future__ import annotations

from collections import Counter
from typing import Iterable
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

MODEL_VERSION = "smartspend-tfidf-logreg-1.0"

# Broad starter examples help the model work before a user has accumulated labels.
# These are explicitly generic examples, not claimed to be real user transactions.
STARTER_EXAMPLES: dict[str, tuple[str, ...]] = {
    "Food": ("restaurant dinner lunch breakfast cafe coffee bakery groceries supermarket vegetables fruits milk", "swiggy zomato food delivery pizza burger takeaway meal", "canteen snacks tea juice dining"),
    "Transportation": ("uber ola taxi cab auto rickshaw metro bus train fuel petrol diesel parking toll", "flight airline railway ticket commute travel fare", "rapido bike ride public transport"),
    "Housing": ("rent apartment house maintenance landlord property society", "home repair plumbing electrician furniture", "mortgage accommodation"),
    "Utilities": ("electricity power bill water bill gas bill internet broadband mobile recharge phone bill", "wifi dth cable utility connection", "postpaid prepaid telecom"),
    "Healthcare": ("hospital doctor clinic pharmacy medicine medical prescription lab test dentist", "apollo pharmacy health checkup diagnostics", "medical insurance copay"),
    "Insurance": ("insurance premium life insurance health insurance vehicle policy", "policy renewal insurer", "term insurance"),
    "Entertainment": ("netflix spotify youtube prime video movie cinema concert gaming subscription", "theatre music streaming ott", "sports event amusement park"),
    "Personal Care": ("salon haircut spa cosmetics skincare barber beauty", "gym fitness wellness personal grooming", "shampoo soap toiletries"),
    "Education": ("college university school tuition course books stationery exam fee", "online learning udemy coursera training", "education fees"),
    "Savings": ("savings deposit recurring deposit fixed deposit investment contribution", "mutual fund sip emergency fund", "retirement savings"),
    "Debt": ("loan emi credit card bill debt repayment interest", "personal loan home loan repayment", "borrowed money"),
    "Shopping": ("amazon flipkart online shopping clothes shoes electronics accessories", "mall retail purchase product order", "marketplace"),
    "Salary": ("monthly salary payroll wages employer pay", "salary credited compensation", "paycheck"),
    "Freelance": ("freelance client project consulting contract invoice payment", "gig work design development services", "professional fee"),
    "Investment": ("dividend stocks shares interest investment returns brokerage", "capital gains bond payout", "portfolio income"),
    "Gift": ("gift received present wedding birthday cash gift", "donation received reward", "festival gift"),
    "Other Expenses": ("miscellaneous other expense uncategorized payment", "general purchase", "unknown expense"),
    "Other Income": ("other income refund received reimbursement", "miscellaneous earnings", "cashback received"),
}


def clean_text(description: str | None, merchant: str | None = None) -> str:
    text = " ".join(x for x in (description or "", merchant or "") if x)
    text = re.sub(r"https?://\S+|www\.\S+", " ", text.lower())
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def build_training_data(categories: list[dict], labelled_transactions: Iterable[dict] = ()) -> tuple[list[str], list[str]]:
    allowed = {str(c["id"]): c for c in categories}
    texts: list[str] = []
    labels: list[str] = []
    by_name = {str(c.get("name", "")).casefold(): c for c in categories}
    for name, examples in STARTER_EXAMPLES.items():
        category = by_name.get(name.casefold())
        if not category:
            continue
        for example in examples:
            texts.append(clean_text(example))
            labels.append(str(category["id"]))
    # Add variants from category names and user-owned labelled records.
    for category in categories:
        cid = str(category["id"])
        name = str(category.get("name", ""))
        if name:
            for suffix in ("payment", "purchase", "bill", "expense", "transaction"):
                texts.append(clean_text(f"{name} {suffix}"))
                labels.append(cid)
    for row in labelled_transactions:
        cid = str(row.get("category_id") or "")
        if cid not in allowed:
            continue
        text = clean_text(row.get("description"), row.get("merchant"))
        if text:
            texts.append(text)
            labels.append(cid)
    return texts, labels


def train_and_predict(categories: list[dict], description: str, merchant: str | None = None,
                      labelled_transactions: Iterable[dict] = ()) -> dict:
    eligible = [c for c in categories if c.get("type") in ("expense", "income", "both") and c.get("is_active", True)]
    if not eligible:
        raise ValueError("No active categories are available for prediction")
    texts, labels = build_training_data(eligible, labelled_transactions)
    counts = Counter(labels)
    # A classifier needs at least two distinct labels. With only one category,
    # return that category transparently rather than failing.
    if len(counts) == 1:
        category_id, = counts.keys()
        confidence = 0.5
        ranked = [(category_id, confidence)]
    else:
        model = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode", sublinear_tf=True, min_df=1)),
            ("classifier", LogisticRegression(max_iter=500, class_weight="balanced", random_state=42)),
        ])
        model.fit(texts, labels)
        sample = clean_text(description, merchant)
        if not sample:
            sample = "unknown transaction"
        probabilities = model.predict_proba([sample])[0]
        ranked = sorted(zip(model.classes_, probabilities), key=lambda item: float(item[1]), reverse=True)
    category_map = {str(c["id"]): c for c in eligible}
    ranked = [(str(cid), float(prob)) for cid, prob in ranked if str(cid) in category_map]
    if not ranked:
        raise ValueError("Unable to map the model prediction to an active category")
    best_id, best_probability = ranked[0]
    return {
        "category_id": best_id,
        "category_name": category_map[best_id]["name"],
        "confidence": round(best_probability, 4),
        "alternatives": [
            {"category_id": cid, "category_name": category_map[cid]["name"], "confidence": round(prob, 4)}
            for cid, prob in ranked[:3]
        ],
        "model_version": MODEL_VERSION,
        "training_samples": len(texts),
        "personalised_samples": sum(1 for row in labelled_transactions if row.get("category_id")),
    }
