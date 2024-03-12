"""
Async example demonstrating devtrace with asyncio functions.

Run with:
    devtrace run examples/async_demo.py
"""

import asyncio
import time

from devtrace import trace


@trace
async def fetch_user_async(user_id: int) -> dict:
    """Simulate an async database lookup."""
    await asyncio.sleep(0.05)
    return {"id": user_id, "name": "Bob"}


@trace
async def fetch_posts_async(user_id: int) -> list[dict]:
    """Simulate fetching posts concurrently."""
    await asyncio.sleep(0.03)
    return [{"post_id": 1, "title": "Hello"}, {"post_id": 2, "title": "World"}]


@trace
async def build_profile(user_id: int) -> dict:
    """Fetch user and posts concurrently."""
    user, posts = await asyncio.gather(
        fetch_user_async(user_id),
        fetch_posts_async(user_id),
    )
    return {"user": user["name"], "post_count": len(posts)}


async def main() -> None:
    profile = await build_profile(user_id=1)
    print("Profile:", profile)


if __name__ == "__main__":
    asyncio.run(main())
