import os
import re

os.environ["TESTING"] = "1"
from copy import deepcopy
from bson import ObjectId
import pytest
from fastapi.testclient import TestClient

from main import create_app
from app.core.database import get_db
from app.modules.auth.service import seed_demo_users


def _matches(doc: dict, query: dict) -> bool:
    if not query:
        return True
    for key, val in query.items():
        if key == "$or":
            if not any(_matches(doc, sub) for sub in val):
                return False
        elif key == "$and":
            if not all(_matches(doc, sub) for sub in val):
                return False
        elif isinstance(val, dict):
            if "$regex" in val:
                flags = re.IGNORECASE if "i" in val.get("$options", "") else 0
                if not re.search(val["$regex"], str(doc.get(key, "")), flags):
                    return False
            if "$ne" in val:
                if doc.get(key) == val["$ne"]:
                    return False
            if "$in" in val:
                if doc.get(key) not in val["$in"]:
                    return False
            if "$gte" in val:
                if doc.get(key, 0) < val["$gte"]:
                    return False
        else:
            if doc.get(key) != val:
                return False
    return True


class _FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class _FakeCursor:
    def __init__(self, docs: list[dict]):
        self._docs = docs

    def sort(self, field: str, direction: int):
        self._docs.sort(
            key=lambda d: str(d.get(field, "")),
            reverse=(direction < 0),
        )
        return self

    def skip(self, n: int):
        self._docs = self._docs[n:]
        return self

    def limit(self, n: int):
        self._docs = self._docs[:n]
        return self

    def __aiter__(self):
        self._idx = 0
        return self

    async def __anext__(self):
        if self._idx >= len(self._docs):
            raise StopAsyncIteration
        item = self._docs[self._idx]
        self._idx += 1
        return deepcopy(item)


class _FakeUpdateResult:
    def __init__(self, modified_count: int):
        self.modified_count = modified_count


class FakeCollection:
    def __init__(self):
        self._docs: list[dict] = []

    async def create_index(self, *args, **kwargs):
        return None

    async def find_one(self, query: dict, projection: dict | None = None):
        for doc in self._docs:
            if _matches(doc, query):
                return deepcopy(doc)
        return None

    def find(self, query: dict | None = None, projection: dict | None = None):
        matched = [deepcopy(d) for d in self._docs if _matches(d, query or {})]
        return _FakeCursor(matched)

    async def count_documents(self, query: dict | None = None) -> int:
        return sum(1 for d in self._docs if _matches(d, query or {}))

    async def insert_one(self, doc: dict):
        copy = deepcopy(doc)
        if "_id" not in copy:
            copy["_id"] = ObjectId()
        self._docs.append(copy)
        return _FakeInsertResult(copy["_id"])

    async def update_one(self, query: dict, update: dict):
        for doc in self._docs:
            if _matches(doc, query):
                if "$set" in update:
                    for k, v in update["$set"].items():
                        doc[k] = deepcopy(v)
                if "$inc" in update:
                    for k, v in update["$inc"].items():
                        doc[k] = doc.get(k, 0) + v
                return _FakeUpdateResult(1)
        return _FakeUpdateResult(0)

    async def delete_one(self, query: dict):
        for i, doc in enumerate(self._docs):
            if _matches(doc, query):
                self._docs.pop(i)
                return _FakeUpdateResult(1)
        return _FakeUpdateResult(0)


class FakeDB:
    def __init__(self):
        self._collections: dict[str, FakeCollection] = {}

    def __getitem__(self, name: str) -> FakeCollection:
        if name not in self._collections:
            self._collections[name] = FakeCollection()
        return self._collections[name]


@pytest.fixture
def fake_db():
    return FakeDB()


@pytest.fixture
def client(fake_db):
    import asyncio

    asyncio.run(seed_demo_users(fake_db))
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
