import json
import struct
import zlib

HEADER = struct.Struct(">II")


def encode(record):
    text = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
    body = text.encode("utf-8")
    return HEADER.pack(len(text), zlib.crc32(body)) + body


def read_all(path):
    """Yield all complete records of a file."""
    with open(path, "rb") as f:
        data = f.read()
    pos = 0
    while pos + HEADER.size <= len(data):
        size, crc = HEADER.unpack_from(data, pos)
        body = data[pos + HEADER.size : pos + HEADER.size + size]
        if len(body) < size or zlib.crc32(body) != crc:
            return
        yield json.loads(body)
        pos += HEADER.size + size


class Log:
    def __init__(self, path):
        self.path = path
        self._file = open(path, "ab")

    def append(self, record):
        self._file.write(encode(record))
        self._file.flush()

    def close(self):
        self._file.close()
