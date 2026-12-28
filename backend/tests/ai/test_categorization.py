from app.ai.categorization import clean_text, train_and_predict


def test_clean_text_removes_urls_and_punctuation():
    assert clean_text("SWIGGY Order #123", "https://example.com") == "swiggy order 123"


def test_model_predicts_food_for_food_delivery_description():
    categories = [
        {"id": "food", "name": "Food", "type": "expense", "is_active": True},
        {"id": "transport", "name": "Transportation", "type": "expense", "is_active": True},
        {"id": "health", "name": "Healthcare", "type": "expense", "is_active": True},
    ]
    result = train_and_predict(categories, "Swiggy dinner order")
    assert result["category_id"] == "food"
    assert 0 <= result["confidence"] <= 1
    assert result["model_version"].startswith("smartspend-tfidf-logreg")


def test_model_uses_current_users_labelled_examples():
    categories = [
        {"id": "food", "name": "Food", "type": "expense", "is_active": True},
        {"id": "transport", "name": "Transportation", "type": "expense", "is_active": True},
    ]
    history = [{"description": "Metro card top up", "merchant": "City Metro", "category_id": "transport"}]
    result = train_and_predict(categories, "Metro card recharge", labelled_transactions=history)
    assert result["personalised_samples"] == 1
