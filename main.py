#!/usr/bin/env python3
import argparse
import asyncio
from mimetypes import guess_file_type
from pathlib import Path
from sys import argv, exit

from aiofiles import open
from aiohttp import web
from minotaur import Inotify, InotifyBase, Mask


async def until_exists(watcher: InotifyBase, path: Path):
    parent = path.parent
    name = Path(path.name)

    if not parent.exists():
        await until_exists(watcher, parent)
    assert parent.exists()

    if path.exists():
        return

    created = Mask.CREATE
    deleted = Mask.DELETE_SELF | Mask.MOVE_SELF
    mask = created | deleted
    fd = watcher.add_watch(parent, mask)

    while True:
        e = await watcher.__anext__()
        if e.wd != fd:
            continue

        if e.mask & created:
            if e.name == name:
                assert path.exists()
                watcher.rm_watch(fd)
                return
        elif e.mask & deleted:
            await until_exists(watcher, parent)
            fd = watcher.add_watch(parent, mask)


async def on_change(path: str):
    real_path = Path(path).resolve()

    with Inotify(blocking=False) as watcher:
        iter = watcher.__aiter__()
        if not real_path.exists():
            await until_exists(iter, real_path)
            yield

        changed = Mask.MODIFY
        deleted = Mask.DELETE_SELF | Mask.MOVE_SELF
        mask = changed | deleted
        fd = watcher.add_watch(real_path, mask)

        while True:
            e = await iter.__anext__()
            if e.wd != fd:
                continue

            if e.mask & changed:
                yield
            elif e.mask & deleted:
                await until_exists(iter, real_path)
                fd = watcher.add_watch(real_path, mask)
                yield


async def inner():
    port = 0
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

    print(f"now listening on port {site.port}")

    # Forever await modifications to the target file.
    async for _ in on_change(tgt_file):
        print(f"{tgt_file} has been modified")
        listener.set_result(None)
        listener = eloop.create_future()


def main():
    asyncio.run(inner())


if __name__ == "__main__":
    main()
