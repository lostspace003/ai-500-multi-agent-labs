"""Part 1: each agent serves its card; the platform fetches it and builds the call from the skill."""
import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import httpx  # noqa: E402
from aiohttp import web  # noqa: E402

from common.cards import CARDS, AgentCard  # noqa: E402


def serve(card):
    app = web.Application()
    app.router.add_get("/.well-known/agent-card.json", lambda request: web.json_response(card.to_json()))
    return app


async def discover(url, skill_id):
    async with httpx.AsyncClient() as http:
        data = (await http.get(f"{url}/.well-known/agent-card.json")).json()
    card = AgentCard(**data)                                   # validates the shape
    skill = next(s for s in card.skills if s["id"] == skill_id)
    return card, skill


async def main():
    runners = []
    for card in CARDS.values():
        runner = web.AppRunner(serve(card)); await runner.setup()
        port = int(card.url.rsplit(":", 1)[1])
        await web.TCPSite(runner, "localhost", port).start(); runners.append(runner)
    print("serving four cards\n")
    for name, card in CARDS.items():
        found, skill = await discover(card.url, card.skills[0]["id"])
        print(f"{found.name} v{found.version} @ {found.url}  skill {skill['id']}: {skill['input']} -> {skill['output']}  health {found.health['status']}")
    for runner in runners:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
