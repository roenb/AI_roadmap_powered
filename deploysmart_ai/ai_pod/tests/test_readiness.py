from fastapi.testclient import TestClient
from app.main import app
from app.db import db
from datetime import datetime

client = TestClient(app)

async def test_data_deletion():
    await db.readiness.insert_one({'user_id': 'test_user', 'createdAt': datetime.now()})
    response = await client.post('/readiness/delete', json={'user_id': 'test_user'})
    assert response.status_code == 200
    assert await db.readiness.find_one({'user_id': 'test_user'}) is None
