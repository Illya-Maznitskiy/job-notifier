import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.crud.user_filtered_jobs import get_filtered_jobs_by_user
from src.db.models import Job, User, UserFilteredJob, UserJob

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def test_returns_only_unseen_jobs_best_first(
    session: AsyncSession,
) -> None:
    me = User(telegram_id=1)
    other = User(telegram_id=2)
    a, b, c = (
        Job(title=t, company="X", url=f"https://x/{t}", score=0)
        for t in "abc"
    )
    session.add_all([me, other, a, b, c])
    await session.flush()  # get ids

    session.add_all([
        UserFilteredJob(user_id=me.id, job_id=a.id, score=10),
        UserFilteredJob(user_id=me.id, job_id=b.id, score=30),
        UserFilteredJob(user_id=me.id, job_id=c.id, score=20),
        UserJob(user_id=me.id, job_id=b.id),  # I saw b
        UserJob(user_id=other.id, job_id=a.id),  # someone else saw a
    ])
    await session.flush()

    jobs = await get_filtered_jobs_by_user(session, me.id)

    assert [j.job_id for j in jobs] == [c.id, a.id]  # b hidden, best first
