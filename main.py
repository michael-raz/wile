#!/usr/bin/env python3
import argparse
import asyncio
from mimetypes import guess_file_type
from pathlib import Path
from sys import argv, exit

from aiofiles import open
from aiohttp import web
from minotaur import Inotify, Mask


async def inner():
    port = 8080
    tgt_file = argv[1]
    eloop = asyncio.get_running_loop()
    listener = eloop.create_future()
    mime = guess_file_type(tgt_file)[0]
    if mime is None:
        print("unable to guess mime type")
        # TODO: Suggest to use a `mime` flag.
        exit(1)

    async def handler(req: web.BaseRequest) -> web.StreamResponse:
        match req.path.removesuffix("/"):
            case "/file":
                async with open(tgt_file, "rb") as file:
                    out = web.Response()
                    out.headers["content-type"] = mime
                    out.headers["cache-control"] = "no-cache"
                    out.body = await file.read()
                    return out
            case "/events":
                await listener
                out = web.Response()
                out.headers["cache-control"] = "no-cache"

                return out
            case "":
                # TODO: read this once into memory
                async with open("index.html", "rb") as file:
                    out = web.Response()
                    out.body = await file.read()
                    out.headers["content-type"] = "text/html"
                    return out
            case _:
                return web.Response(status=404)

    # Start the server.
    server = web.Server(handler)
    runner = web.ServerRunner(server)
    await runner.setup()
    site = web.TCPSite(runner, port=port)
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
