#!/usr/bin/env -S python3 -BOO
import json
import os
import subprocess
import sys

from urllib.parse import urlparse, parse_qs, urlencode, urlunparse


ANSI_RESET = "\x1b[0m"
ANSI_BOLD = "\x1b[1m"
ANSI_BLINK_4 = "\x1b[5m"
ANSI_BLUE_4 = "\x1b[94m"
ANSI_CLS_4 = "\x1b[H\x1b[J"
ANSI_CYAN_4 = "\x1b[96m"
ANSI_GREEN_4 = "\x1b[92m"
ANSI_HEADER_4 = "\x1b[95m"
ANSI_RED_4 = "\x1b[91m"

USER_DIR = os.path.expanduser("~")
CUR_DIR = os.getcwd()
HAR_FILE = os.path.join(USER_DIR, "Downloads", "ig.har")
OUTPUT_DIR = CUR_DIR


def parse_argv(argv: list[str]) -> None:
    # only arguments are valid for now
    # first argument is custom har file path
    if argv:
        path, *argv = argv
        global HAR_FILE
        HAR_FILE = os.path.abspath(os.path.expanduser(path))


def info(*msg: str, sep: str = " ", end: str = "\n") -> None:
    print(f"{ANSI_BOLD}INFO: {ANSI_RESET}", end="")
    print(*msg, sep=sep, end=end)


def error(*msg: str, sep: str = " ", end: str = "\n") -> None:
    print(f"{ANSI_BOLD}{ANSI_RED_4}ERROR: {ANSI_RESET}", end="", file=sys.stderr)
    print(*msg, sep=sep, end=end, file=sys.stderr)


def fatal(*msg: str, sep: str = " ", end: str = "\n") -> None:
    print(f"{ANSI_BOLD}{ANSI_RED_4}FATAL: {ANSI_RESET}", end="", file=sys.stderr)
    print(*msg, sep=sep, end=end, file=sys.stderr)
    sys.exit(2)


def clean_url(url: str):
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    # remove byte range params
    qs.pop("bytestart", None)
    qs.pop("byteend", None)
    # rebuild query
    new_query = urlencode(qs, doseq=True)
    return urlunparse(parsed._replace(query=new_query))


def main() -> int:
    err_code = 0
    parse_argv(sys.argv[1: ])

    try:
        with open(HAR_FILE) as f:
            har = json.load(f)
    except FileNotFoundError:
        fatal(f"no such har file: {HAR_FILE}")
    except IsADirectoryError:
        fatal(f"is a directory: {HAR_FILE}")
    except PermissionError:
        fatal(f"access denied to har file: {HAR_FILE}")
    except OSError as e:
        fatal(f"OS error; {e.strerror}: {HAR_FILE}")
    except UnicodeDecodeError:
        fatal(f"does not appear to contain text: {HAR_FILE}")

    entries = har["log"]["entries"]
    urls = set()

    for entry in entries:
        req = entry["request"]
        res = entry["response"]

        url = req["url"]
        headers = {h["name"].lower(): h["value"] for h in res["headers"]}
        content_type = headers.get("content-type", "")

        #if "video/mp4" in content_type:
        if "video/mp4" in content_type and "fbcdn.net" in url:
            cleaned = clean_url(url)
            urls.add(cleaned)

    info(f"found {len(urls)} candidate videos")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for i, url in enumerate(urls):
        info(f"downloading video {i}")
        output_file = os.path.join(OUTPUT_DIR, f"video-{i}.mp4")
        ret = subprocess.run(
            [
                "curl",
                "-L",
                "-o", output_file,
                url,
            ],
            check=False,
            capture_output=True,
        )
        if ret.returncode != 0:
            error(f"failed to get video {url}")
            error(f"STDERR: {ret.stderr}")
            err_code = err_code or 1
            continue

    return err_code


if __name__ == "__main__":
    sys.exit(main())
