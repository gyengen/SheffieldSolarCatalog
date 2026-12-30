#!/usr/bin/env python3
"""Minimal local static server supporting HTTP Range (206 Partial Content) and CORS."""

from __future__ import annotations

import argparse
import os
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)")


class RangeCorsHandler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def end_headers(self) -> None:
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Range, Content-Type")
        self.send_header("Access-Control-Expose-Headers", "Content-Range, Content-Length, Accept-Ranges")
        super().end_headers()

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_HEAD(self) -> None:
        try:
            super().do_HEAD()
        finally:
            self._range_remaining = None

    def _send_416(self, size: int) -> None:
        self.send_response(416)
        self.send_header("Content-Range", f"bytes */{size}")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def send_head(self):
        self._range_remaining = None
        path = self.translate_path(self.path)
        if os.path.isdir(path) or not os.path.isfile(path):
            return super().send_head()

        range_header = self.headers.get("Range")
        if not range_header:
            return super().send_head()

        try:
            f = open(path, "rb")
            fs = os.fstat(f.fileno())
        except OSError:
            self.send_error(404, "File not found")
            return None

        size = fs.st_size
        match = RANGE_RE.fullmatch(range_header.strip())
        if not match:
            f.close()
            self._send_416(size)
            return None

        start_s, end_s = match.groups()
        if start_s == "" and end_s == "":
            f.close()
            self._send_416(size)
            return None
        if start_s == "":
            suffix_len = int(end_s)
            if suffix_len <= 0 or size == 0:
                f.close()
                self._send_416(size)
                return None
            start = max(0, size - suffix_len)
            end = size - 1
        else:
            start = int(start_s)
            end = int(end_s) if end_s else size - 1

        if size == 0 or start >= size or start > end:
            f.close()
            self._send_416(size)
            return None

        end = min(end, size - 1)
        length = end - start + 1

        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(length))
        self.send_header("Last-Modified", self.date_time_string(fs.st_mtime))
        self.end_headers()

        f.seek(start)
        self._range_remaining = length
        return f

    def copyfile(self, source, outputfile) -> None:
        remaining = getattr(self, "_range_remaining", None)
        if remaining is None:
            return super().copyfile(source, outputfile)
        try:
            while remaining > 0:
                chunk = source.read(min(65536, remaining))
                if not chunk:
                    break
                outputfile.write(chunk)
                remaining -= len(chunk)
        finally:
            self._range_remaining = None

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        super().log_message(format, *args)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--dir", default="explorer")
    args = parser.parse_args()

    handler = partial(RangeCorsHandler, directory=os.path.abspath(args.dir))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Serving {os.path.abspath(args.dir)} at http://127.0.0.1:{args.port}/ (Range + CORS enabled)", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
