"""Download a small, balanced slice of OpenSLR SLR70 (Nigerian English).

Usage:
    python benchmark/fetch_slr70.py              # 120 clips
    python benchmark/fetch_slr70.py --clips 20   # a quick test

Writes the audio and manifest.csv to data/slr70/.

The full dataset is about 1.2 GB of zip files. A zip keeps its table of contents
at the end, so we can ask the server for just that part, then for just the clips
we picked. That saves a lot of mobile data.

SLR70 is (c) Google, licensed CC BY-SA 4.0: https://openslr.org/70/
It's clean, read-aloud speech, not real voice notes.
"""
import argparse
import csv
import io
import random
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections import defaultdict

from datasets_io import COLUMNS, DATA

BASE = "https://www.openslr.org/resources/70"
OUT = DATA / "slr70"


def fetch(url, headers=None, method="GET", tries=6):
    """Request a URL and return the response and its body. If the server says it's busy, wait and retry, longer each time."""
    for attempt in range(1, tries + 1):
        try:
            request = urllib.request.Request(url, headers=headers or {}, method=method)
            with urllib.request.urlopen(request, timeout=60) as r:
                return r, r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            code = getattr(e, "code", None)  # only HTTP errors have a code
            if attempt == tries or (code is not None and code != 429 and code < 500):
                raise  # e.g. 404: retrying won't help
            time.sleep(2 ** attempt)


class RemoteFile(io.RawIOBase):
    """Lets zipfile read a file on a web server as if it were on disk."""

    def __init__(self, url):
        response, _ = fetch(url, method="HEAD")  # HEAD = just the headers, not the file
        self.url = response.url  # where we ended up after redirects
        self.size = int(response.headers["Content-Length"])
        self.pos = 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=io.SEEK_SET):
        self.pos = offset + {io.SEEK_SET: 0, io.SEEK_CUR: self.pos, io.SEEK_END: self.size}[whence]
        return self.pos

    def readinto(self, buffer):
        if self.pos >= self.size or not len(buffer):
            return 0
        end = min(self.pos + len(buffer), self.size) - 1
        response, data = fetch(self.url, {"Range": f"bytes={self.pos}-{end}"})
        if response.status != 206:  # 206 = "partial content"; 200 would be the whole file
            raise OSError("this server can't send part of a file")
        buffer[:len(data)] = data
        self.pos += len(data)
        return len(data)


def read_index(gender):
    """Return [(clip id, sentence)] from line_index_<gender>.tsv."""
    _, body = fetch(f"{BASE}/line_index_{gender}.tsv")
    lines = body.decode("utf-8").splitlines()
    rows = [line.split("\t") for line in lines if line.strip()]
    return [(row[0].strip(), row[-1].strip()) for row in rows]


def speaker_of(clip_id):
    # ids look like ngf_01234_0123456789: group, speaker, sentence
    return clip_id.rsplit("_", 1)[0]


def pick(rows, n, rng):
    """Take clips one speaker at a time, so nobody dominates the slice."""
    by_speaker = defaultdict(list)
    for row in sorted(rows):
        by_speaker[speaker_of(row[0])].append(row)
    queues = list(by_speaker.values())
    rng.shuffle(queues)
    for queue in queues:
        rng.shuffle(queue)

    picked = []
    while len(picked) < n and any(queues):
        for queue in queues:
            if queue and len(picked) < n:
                picked.append(queue.pop())
    return picked


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--clips", type=int, default=120, help="how many clips, half female and half male")
    p.add_argument("--seed", type=int, default=70, help="same seed = same clips, so results can be repeated")
    args = p.parse_args()
    if args.clips < 2:
        sys.exit("--clips must be at least 2")

    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    manifest = []
    for gender, n in (("female", args.clips // 2), ("male", args.clips - args.clips // 2)):
        picked = pick(read_index(gender), n, rng)
        # The buffer turns zipfile's many tiny reads into fewer, bigger requests
        remote = io.BufferedReader(RemoteFile(f"{BASE}/en_ng_{gender}.zip"), buffer_size=256 * 1024)
        with zipfile.ZipFile(remote) as z:
            members = {name.rsplit("/", 1)[-1]: name for name in z.namelist()}
            for i, (clip_id, text) in enumerate(picked, 1):
                name = f"{clip_id}.wav"
                if not (OUT / name).exists():
                    audio = z.read(members[name])  # also checks the file isn't corrupted
                    (OUT / name).write_bytes(audio)
                manifest.append([name, speaker_of(clip_id), "english", "read_aloud", text])
                print(f"{gender} {i}/{len(picked)}  {name}", flush=True)

    # Written last, so a half-finished download never looks complete
    with open(OUT / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        writer.writerows(manifest)
    speakers = len({row[1] for row in manifest})
    print(f"{len(manifest)} clips from {speakers} speakers in {OUT}. Next: python benchmark/run.py slr70")


if __name__ == "__main__":
    main()
