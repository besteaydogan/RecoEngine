import json
import os
import time
from contextlib import closing
from types import SimpleNamespace
from uuid import uuid4

import psycopg2
import pytest
import pytest_asyncio
from kafka import KafkaProducer
from sqlalchemy import delete, func, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from api.orm_models import ProcessedKafkaEvent, UserView
from database import ASYNC_DATABASE_URL
from kafka_stream.consumer import event_key, process_message


DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/data-db")
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")


def product_view(user_id, product_id, message_id=None):
    event = {
        "userid": user_id,
        "properties": {"productid": product_id},
        "timestamp": "2026-01-01T10:00:00+00:00",
    }
    if message_id is not None:
        event["messageid"] = message_id
    return event


def history_counts(user_id):
    with closing(psycopg2.connect(DATABASE_URL)) as db, db.cursor() as cursor:
        cursor.execute(
            "SELECT product_id, COUNT(*) FROM user_views WHERE user_id = %s GROUP BY product_id",
            (user_id,),
        )
        return dict(cursor.fetchall())


def test_kafka_to_postgres_deduplicates_republished_event_ids():
    user_id = f"test-user-{uuid4()}"
    first_id, distinct_id, marker_id = (str(uuid4()) for _ in range(3))
    original = product_view(user_id, "product_999", first_id)
    distinct = product_view(user_id, "product_999", distinct_id)
    marker = product_view(user_id, "product_marker", marker_id)

    try:
        with closing(KafkaProducer(
            bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda event: json.dumps(event).encode("utf-8"),
        )) as producer:
            for event in (original, original, distinct, marker):
                producer.send("product-views", value=event, partition=0).get(timeout=10)

        deadline = time.monotonic() + 20
        counts = history_counts(user_id)
        while "product_marker" not in counts and time.monotonic() < deadline:
            time.sleep(0.2)
            counts = history_counts(user_id)

        # The marker is in the same partition and is written after both copies.
        assert counts == {"product_999": 2, "product_marker": 1}
    finally:
        keys = [psycopg2.Binary(event_key(record({}), message_id)) for message_id in (first_id, distinct_id, marker_id)]
        with closing(psycopg2.connect(DATABASE_URL)) as db, db, db.cursor() as cursor:
            cursor.execute("DELETE FROM user_views WHERE user_id = %s", (user_id,))
            cursor.execute("DELETE FROM processed_kafka_events WHERE event_key = ANY(%s)", (keys,))


def record(event, topic="test-product-views", offset=0):
    return SimpleNamespace(
        topic=topic,
        partition=0,
        offset=offset,
        timestamp=1767261600000,
        value=json.dumps(event).encode("utf-8"),
    )


@pytest_asyncio.fixture
async def session():
    engine = create_async_engine(ASYNC_DATABASE_URL)
    try:
        async with async_sessionmaker(engine)() as db:
            yield db
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_legacy_record_replay_does_not_duplicate_or_restore_deleted_history(session):
    user_id = f"test-user-{uuid4()}"
    topic = f"test-product-views-{uuid4()}"
    event = product_view(user_id, "product_999")
    original = record(event, topic, offset=0)
    distinct = record(event, topic, offset=1)
    history = select(func.count()).select_from(UserView).where(UserView.user_id == user_id)

    try:
        await process_message(session, original)
        await process_message(session, original)
        await process_message(session, distinct)
        async with session.begin():
            assert await session.scalar(history) == 2
            await session.execute(delete(UserView).where(UserView.user_id == user_id))

        await process_message(session, original)
        async with session.begin():
            assert await session.scalar(history) == 0
    finally:
        async with session.begin():
            await session.execute(delete(UserView).where(UserView.user_id == user_id))
            await session.execute(delete(ProcessedKafkaEvent).where(ProcessedKafkaEvent.event_key.in_(
                [event_key(original, None), event_key(distinct, None)]
            )))


@pytest.mark.asyncio
async def test_failed_history_insert_does_not_claim_event_id(session):
    message_id = str(uuid4())
    user_id = f"test-user-{uuid4()}"
    invalid = record(product_view("x" * 101, "product_999", message_id))
    valid = record(product_view(user_id, "product_999", message_id))
    key = event_key(valid, message_id)

    try:
        with pytest.raises(DBAPIError):
            await process_message(session, invalid)
        async with session.begin():
            assert await session.get(ProcessedKafkaEvent, key) is None

        await process_message(session, valid)
        async with session.begin():
            assert await session.scalar(select(func.count()).select_from(UserView).where(UserView.user_id == user_id)) == 1
    finally:
        async with session.begin():
            await session.execute(delete(UserView).where(UserView.user_id == user_id))
            await session.execute(delete(ProcessedKafkaEvent).where(ProcessedKafkaEvent.event_key == key))
