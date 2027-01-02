from unittest.mock import AsyncMock, patch

import pytest

from src.telegram.job_utils import alert_admin, bot
from src.utils.fetching import fetch_orchestrator

pytestmark = pytest.mark.asyncio


async def test_alert_sends() -> None:
    with patch.object(
        bot, "send_message", new_callable=AsyncMock
    ) as mock_send:
        await alert_admin("hi")
        mock_send.assert_called_once()


async def test_alert_never_raises() -> None:
    # Telegram down must not break fetch loops
    with patch.object(
        bot, "send_message", new_callable=AsyncMock, side_effect=Exception()
    ) as mock_send:
        await alert_admin("hi")
        mock_send.assert_called_once()


async def test_empty_fetcher_alerts() -> None:
    fakes = {
        "good": AsyncMock(return_value=[{"url": "x"}]),
        "bad": AsyncMock(return_value=[]),
    }
    with patch.object(fetch_orchestrator, "FETCHERS", fakes), patch.object(
        fetch_orchestrator, "alert_admin", new_callable=AsyncMock
    ) as alert:
        await fetch_orchestrator.run_all_fetchers()

    text = alert.call_args[0][0]
    assert "bad" in text.splitlines()[0]
    assert "good" not in text.splitlines()[0]
