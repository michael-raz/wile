#!/usr/bin/env python3
import argparse
import asyncio
import errno
from mimetypes import guess_file_type
from pathlib import Path
from sys import exit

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


async def read_file(path):
    async with open(path, "rb") as file:
        return await file.read()


async def inner():
    # Parse CLI arguments.
    parser = argparse.ArgumentParser(
        prog="wile",
        description="Host a file and auto-refresh the page when it changes.",
    )
    parser.add_argument("file")
    parser.add_argument("-p", "--port", type=int, default=0)
    parser.add_argument("-m", "--mime")
    parser.add_argument("--version", action="version", version="%(prog)s 0.1.0")
    args = parser.parse_args()

    if args.mime is None:
        args.mime = guess_file_type(args.file)[0]
    if args.mime is None:
        print("unable to guess mime type")
        print("use `--mime` to explicitly set a mime type")
        exit(1)

    # Store files into memeory.
    index = await read_file(f"{Path(__file__).parent}/index.html")
    file = await read_file(args.file)

    async def handler(req: web.BaseRequest) -> web.StreamResponse:
        match req.path.removesuffix("/"):
            case "/file":
                out = web.Response()
                out.headers["content-type"] = args.mime
                out.headers["cache-control"] = "no-cache"
                out.body = file
                return out
            case "/events":
                await listener
                out = web.Response()
                out.headers["cache-control"] = "no-cache"

                return out
            case "":
                out = web.Response()
                out.headers["content-type"] = "text/html"
                out.body = index
                return out
            case _:
                return web.Response(status=404)

    # Start the server.
    server = web.Server(handler)
    runner = web.ServerRunner(server)
    await runner.setup()
    site = web.TCPSite(runner, port=args.port)
    try:
        await site.start()
    except OSError as e:
        print("failed to bind server")
        match e.errno:
            case errno.EADDRINUSE:
                if args.port != 0:
                    print(f"port {args.port} is probably already in use")
            case errno.EACCES:
                print("permission denied")
                if args.port != 0:
                    print(f"port {args.port} is might be to low")
                    print(
                        "try a higher port number or try not giving a port number at all"
                    )
            case _:
                raise
        exit(1)

    print(f"listening to port {site.port}")

    # Forever await modifications to the target file.
    eloop = asyncio.get_running_loop()
    listener = eloop.create_future()
    async for _ in on_change(args.file):
        print(f"{args.file} has been modified")
        file = await read_file(args.file)
        listener.set_result(None)
        listener = eloop.create_future()


def main():
    try:
        asyncio.run(inner())
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
