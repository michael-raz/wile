#!/usr/bin/env python3
import argparse
import asyncio
from pathlib import Path
from sys import argv

from aiofiles import open
from aiohttp import web
from minotaur import Inotify, Mask


async def inner():
    port = 8080
    tgt_file = argv[1]
    eloop = asyncio.get_running_loop()
    listener = eloop.create_future()

    async def handler(req: web.BaseRequest) -> web.StreamResponse:
        match req.path.removesuffix("/"):
            case "/file":
                async with open(tgt_file, "rb") as file:
                    return web.Response(body=await file.read())
            case "/events":
                await listener

                return web.Response()
            case "":
                # TODO: read this once into memory
                async with open("index.html", "rb") as file:
                    return web.Response(body=await file.read())
            case _:
                return web.Response(status=404)

    # Start the server.
    server = web.Server(handler)
    runner = web.ServerRunner(server)
    await runner.setup()
    site = web.TCPSite(runner, "localhost", port)
    await site.start()

    # Forever await modifications to the target file.
    with Inotify(blocking=False) as watcher:
        watcher.add_watch(Path(tgt_file), Mask.MODIFY)
        async for _ in watcher:
            listener.set_result(None)
            listener = eloop.create_future()


def main():
    asyncio.run(inner())


if __name__ == "__main__":
    main()
