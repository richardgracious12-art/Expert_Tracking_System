import os
import tempfile
import pytest
from fastapi.testclient import TestClient

@pytest.fixture
def client(tmp_path, monkeypatch):
    dbfile=tmp_path/'test.sqlite'
    monkeypatch.setenv('DATABASE_URL',f'sqlite:///{dbfile}')
    # app.db is imported lazily below, so configure the engine before import in a fresh test process.
    from app.main import app
    from app.db import engine, Base, SessionLocal
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        from app.db import CategoryRecord
        defaults=[('Salary','income'),('Food','expense'),('Transport','expense')]
        for name,kind in defaults: db.add(CategoryRecord(id=f'default-{name}',user_id=None,name=name,type=kind,is_system=True))
        db.commit()
    with TestClient(app) as c: yield c
