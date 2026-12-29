import pytest
pytestmark = pytest.mark.skip(reason="Legacy SQLite/local-JWT tests superseded by Supabase Auth + RLS integration tests")
def register(client,email='richard@example.com'):
    r=client.post('/auth/register',json={'email':email,'password':'StrongPassword123','full_name':'Richard'})
    assert r.status_code==201,r.text
    return r.json()['access_token']
def auth(token):return {'Authorization':f'Bearer {token}'}
def test_health_and_auth(client):
    assert client.get('/health').status_code==200
    token=register(client)
    assert client.get('/auth/me',headers=auth(token)).json()['email']=='richard@example.com'
    assert client.post('/auth/login',json={'email':'richard@example.com','password':'StrongPassword123'}).status_code==200
    assert client.post('/auth/login',json={'email':'richard@example.com','password':'wrong'}).status_code==401
    assert client.get('/accounts/').status_code==401

def test_accounts_categories_transactions_and_balances(client):
    token=register(client);h=auth(token)
    a=client.post('/accounts/',headers=h,json={'name':'Main bank','account_type':'bank','currency':'INR','opening_balance':'1000.00'})
    b=client.post('/accounts/',headers=h,json={'name':'Savings','account_type':'bank','currency':'INR','opening_balance':'0'})
    assert a.status_code==201 and b.status_code==201
    aid,bid=a.json()['id'],b.json()['id']
    cat=client.post('/categories/',headers=h,json={'name':'Dining','type':'expense'})
    assert cat.status_code==201
    income=client.post('/transactions/',headers=h,json={'description':'Salary','amount':'500.00','transaction_type':'income','date':'2026-12-20','account_id':aid,'currency':'INR'})
    expense=client.post('/transactions/',headers=h,json={'description':'Lunch','amount':'100.00','transaction_type':'expense','date':'2026-12-20','account_id':aid,'category_id':cat.json()['id'],'currency':'INR'})
    transfer=client.post('/transactions/',headers=h,json={'description':'Move savings','amount':'200.00','transaction_type':'transfer','date':'2026-12-20','source_account_id':aid,'dest_account_id':bid,'currency':'INR'})
    assert income.status_code==201 and expense.status_code==201 and transfer.status_code==201,(income.text,expense.text,transfer.text)
    balances=client.get('/transactions/balances',headers=h).json()['accounts']
    byid={x['account_id']:x['balance'] for x in balances}
    assert float(byid[aid])==1200.0
    assert float(byid[bid])==200.0
    assert client.get('/transactions/',headers=h).json()['total_count']==3
    assert client.delete(f"/transactions/{expense.json()['id']}",headers=h).status_code==204
    balances=client.get('/transactions/balances',headers=h).json()['accounts']
    byid={x['account_id']:x['balance'] for x in balances}
    assert float(byid[aid])==1300.0

def test_user_isolation(client):
    token_a=register(client,'a@example.com');token_b=register(client,'b@example.com')
    a=client.post('/accounts/',headers=auth(token_a),json={'name':'Private','account_type':'cash','currency':'INR','opening_balance':'0'})
    assert a.status_code==201
    assert client.get(f"/accounts/{a.json()['id']}",headers=auth(token_b)).status_code==404
    assert client.get('/accounts/',headers=auth(token_b)).json()['accounts']==[]

def test_partial_refunds_and_refund_limit(client):
    token=register(client,'refund@example.com');h=auth(token)
    account=client.post('/accounts/',headers=h,json={'name':'Wallet','account_type':'wallet','currency':'INR','opening_balance':'1000'}).json()
    expense=client.post('/transactions/',headers=h,json={'description':'Shoes','amount':'600.00','transaction_type':'expense','date':'2026-12-20','account_id':account['id'],'currency':'INR'})
    assert expense.status_code==201
    original=expense.json()
    first=client.post('/transactions/',headers=h,json={'description':'Partial return','amount':'200.00','transaction_type':'refund','date':'2026-12-21','account_id':account['id'],'original_transaction_id':original['id'],'currency':'INR'})
    assert first.status_code==201,first.text
    second=client.post('/transactions/',headers=h,json={'description':'Second return','amount':'400.00','transaction_type':'refund','date':'2026-12-21','account_id':account['id'],'original_transaction_id':original['id'],'currency':'INR'})
    assert second.status_code==201,second.text
    over=client.post('/transactions/',headers=h,json={'description':'Too much','amount':'0.01','transaction_type':'refund','date':'2026-12-21','account_id':account['id'],'original_transaction_id':original['id'],'currency':'INR'})
    assert over.status_code==400
    balances=client.get('/transactions/balances',headers=h).json()['accounts']
    assert float(balances[0]['balance'])==1000.0

def test_transaction_update_and_restart_persistence(client):
    token=register(client,'persist@example.com');h=auth(token)
    account=client.post('/accounts/',headers=h,json={'name':'Checking','account_type':'bank','currency':'INR','opening_balance':'50'}).json()
    tx=client.post('/transactions/',headers=h,json={'description':'Initial','amount':'100','transaction_type':'income','date':'2026-12-20','account_id':account['id'],'currency':'INR'}).json()
    updated=client.patch(f"/transactions/{tx['id']}",headers=h,json={'amount':'125','description':'Updated income'})
    assert updated.status_code==200 and float(updated.json()['amount'])==125
    # A fresh database session sees the same committed record, proving persistence beyond request scope.
    from app.db import SessionLocal, TransactionRecord
    with SessionLocal() as db:
        persisted=db.get(TransactionRecord,tx['id'])
        assert persisted is not None and persisted.description=='Updated income'

def test_refresh_logout_and_profile(client):
    registration=client.post('/auth/register',json={'email':'session@example.com','password':'StrongPassword123','full_name':'Session User'}).json()
    token=registration['access_token'];refresh=registration['refresh_token']
    renewed=client.post('/auth/refresh',json={'refresh_token':refresh})
    assert renewed.status_code==200
    h=auth(renewed.json()['access_token'])
    profile=client.get('/user/profile',headers=h)
    assert profile.status_code==200 and profile.json()['full_name']=='Session User'
    updated=client.patch('/user/profile',headers=h,json={'full_name':'Updated Name','timezone':'Asia/Kolkata'})
    assert updated.status_code==200 and updated.json()['full_name']=='Updated Name'
    assert client.post('/auth/logout',headers=h).status_code==200
    assert client.get('/auth/me',headers=h).status_code==401
    assert client.post('/auth/refresh',json={'refresh_token':refresh}).status_code==401

def test_transaction_filters_and_category_refund_totals(client):
    token=register(client,'totals@example.com');h=auth(token)
    account=client.post('/accounts/',headers=h,json={'name':'Current','account_type':'bank','currency':'INR','opening_balance':'0'}).json()
    category=client.post('/categories/',headers=h,json={'name':'Dining','type':'expense'}).json()
    expense=client.post('/transactions/',headers=h,json={'description':'Dinner','amount':'250','transaction_type':'expense','date':'2026-12-20','account_id':account['id'],'category_id':category['id'],'currency':'INR'}).json()
    client.post('/transactions/',headers=h,json={'description':'Dinner refund','amount':'50','transaction_type':'refund','date':'2026-12-21','account_id':account['id'],'original_transaction_id':expense['id'],'currency':'INR'})
    filtered=client.get('/transactions/?transaction_type=expense&min_amount=200&start_date=2026-12-20',headers=h)
    assert filtered.status_code==200 and filtered.json()['total_count']==1
    totals=client.get('/reports/category-totals',headers=h).json()['categories']
    assert totals[0]['category_name']=='Dining' and float(totals[0]['net_expense'])==200.0

def test_account_and_category_updates_and_archive(client):
    token=register(client,'crud@example.com');h=auth(token)
    account=client.post('/accounts/',headers=h,json={'name':'Cash','account_type':'cash','currency':'INR','opening_balance':'25'}).json()
    changed=client.patch(f"/accounts/{account['id']}",headers=h,json={'name':'Pocket cash'})
    assert changed.status_code==200 and changed.json()['name']=='Pocket cash'
    category=client.post('/categories/',headers=h,json={'name':'Books','type':'expense'}).json()
    updated=client.patch(f"/categories/{category['id']}",headers=h,json={'name':'Study books'})
    assert updated.status_code==200 and updated.json()['name']=='Study books'
    assert client.delete(f"/categories/{category['id']}",headers=h).status_code==204
    assert client.delete(f"/accounts/{account['id']}",headers=h).status_code==204
    assert client.get('/accounts/',headers=h).json()['accounts']==[]

def test_original_expense_cannot_be_deleted_while_refund_exists(client):
    token=register(client,'refund-delete@example.com');h=auth(token)
    account=client.post('/accounts/',headers=h,json={'name':'Bank','account_type':'bank','currency':'INR','opening_balance':'0'}).json()
    expense=client.post('/transactions/',headers=h,json={'description':'Purchase','amount':'100','transaction_type':'expense','date':'2026-12-20','account_id':account['id'],'currency':'INR'}).json()
    refund=client.post('/transactions/',headers=h,json={'description':'Return','amount':'25','transaction_type':'refund','date':'2026-12-21','account_id':account['id'],'original_transaction_id':expense['id'],'currency':'INR'})
    assert refund.status_code==201
    assert client.delete(f"/transactions/{expense['id']}",headers=h).status_code==409


def test_supabase_configuration_disables_legacy_local_auth(client, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://example.supabase.co")
    response = client.post(
        "/auth/register",
        json={"email": "legacy@example.com", "password": "StrongPassword123", "full_name": "Legacy"},
    )
    assert response.status_code == 410
    assert "Supabase Auth" in response.json()["detail"]

def test_readiness_supports_get_and_head(client):
    get_response = client.get('/health/ready')
    head_response = client.head('/health/ready')
    assert get_response.status_code == 200
    assert head_response.status_code == 200
    assert head_response.content == b''