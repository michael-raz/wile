# wile
wile is a file hosting program that auto-refreshes when the file is changed.

## The Why
Why not use something like `python3 -m http.server -p 8080 FILE` instead?
Because changing the file, won't update the page.
At worst, this may cause you to believe that a change hasn't worked, since nothing on web page hasn't updated.
At best, after _every_ change you'll have to manually refresh the web page.

## How to Run
Dependencies:
* Python3
* aifiles
* aiohttp
* minotaur

All of these dependencies (except for Python) can be installed via [pip](https://pip.pypa.io/en/stable/).
Once all the dependencies are installed, download this repository, then run `main.py`.

If you're using nix, there is a nix flake in this repository that you can use.
For example:
```bash
$ nix shell github:michael-raz/wile
$ wile --version
wile 0.1.0
```

## Disclaimer
wile is intended for privately hosting a file while working on it, not hosting a file to the public internet.
Using wile to host to the public internet is **very risky**.

If you want to use wile on a remote server, it's recommended to port forward using ssh to your local machine.
For example, run the following on the remote machine
```bash
$ wile FILE --port 8080
```
Then run the following on your local machine
```bash
$ ssh -NL 8080:localhost:8080 REMOTE
```
Now you can visit `http://localhost:8080` to see the file.
