"""Click through the to-do app the team built, in a real browser. Works for any stack built from the to-do specs.

    APP_URL=http://localhost:18000 uv run pytest tests/e2e
"""
import os
import re
import uuid

import pytest
from playwright.sync_api import Page, expect

APP_URL = os.getenv("APP_URL")
LEFT = re.compile(r"(\d+) tasks? left")

pytestmark = [pytest.mark.e2e, pytest.mark.skipif(not APP_URL, reason="needs a running app; set APP_URL")]


def tasks_left(page: Page) -> int:
    counter = page.get_by_text(LEFT).first
    expect(counter).to_be_visible()
    return int(LEFT.search(counter.inner_text()).group(1))


def add(page: Page, text: str) -> None:
    page.get_by_label("New task").fill(text)
    page.get_by_role("button", name="Add", exact=True).click()
    expect(page.get_by_role("checkbox", name=text)).to_be_visible()


def row(page: Page, text: str):
    """The smallest element holding both the task's checkbox and its Delete button."""
    return (page.locator("li, tr, div, article, section")
            .filter(has=page.get_by_role("checkbox", name=text))
            .filter(has=page.get_by_role("button", name="Delete"))
            .last)


def test_add_complete_reload_and_delete(page: Page):
    page.goto(APP_URL)
    start = tasks_left(page)
    first, second = f"Buy milk {uuid.uuid4().hex[:6]}", f"Walk dog {uuid.uuid4().hex[:6]}"

    add(page, first)
    add(page, second)
    expect(page.get_by_text(LEFT).first).to_have_text(re.compile(rf"\b{start + 2} tasks? left"))

    page.get_by_role("checkbox", name=first).check()
    expect(page.get_by_text(LEFT).first).to_have_text(re.compile(rf"\b{start + 1} tasks? left"))

    page.reload()
    expect(page.get_by_role("checkbox", name=first)).to_be_checked()
    expect(page.get_by_role("checkbox", name=second)).not_to_be_checked()

    row(page, second).get_by_role("button", name="Delete").click()
    expect(page.get_by_role("checkbox", name=second)).to_have_count(0)
    page.reload()
    expect(page.get_by_role("checkbox", name=second)).to_have_count(0)
    expect(page.get_by_role("checkbox", name=first)).to_be_visible()
    assert tasks_left(page) == start

