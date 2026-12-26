"""Both directions against the zlib of Python and, where there is one, the system gzip.

    python3 test/interop.py PROGRAM WORKDIR

PROGRAM is test/interop/main.xl built. WORKDIR is an empty directory for its files.
"""
import gzip
import os
import random
import shutil
import subprocess
import sys
import zlib

PROGRAM = os.path.abspath(sys.argv[1])
WORK = os.path.abspath(sys.argv[2])
WBITS = {"raw": lambda bits: -bits, "zlib": lambda bits: bits, "gzip": lambda bits: 16 + bits}


def path(name):
    return os.path.join(WORK, name)


def write(name, data):
    with open(path(name), "wb") as file:
        file.write(data)


def read(name):
    with open(path(name), "rb") as file:
        return file.read()


def run(mode, form, level, bits, data):
    write("in", data)
    done = subprocess.run([PROGRAM, mode, form, str(level), "%02d" % bits, path("in"), path("out")],
                          capture_output=True, timeout=120)
    if done.returncode != 0:
        raise AssertionError(f"{mode} {form} level {level} window {bits}: exit {done.returncode} {done.stdout!r}")
    return read("out")


def samples():
    made = random.Random(1951)
    words = [b"the ", b"stream ", b"of ", b"bytes, ", b"window\n", b"match "]
    text = b"".join(made.choice(words) for _ in range(40000))
    noise = bytes(made.getrandbits(8) for _ in range(70000))
    return {
        "empty": b"",
        "one byte": b"x",
        "text": text,
        "noise": noise,
        "zeros": bytes(300000),
        "mixed": text[:50000] + noise[:20000] + bytes(40000) + text[:50000] + noise[:20000],
    }


def zlib_pack(form, level, bits, data):
    # zlib has no 256-byte window for the raw and gzip forms.
    packer = zlib.compressobj(level, zlib.DEFLATED, WBITS[form](bits))
    half = len(data) // 2
    return packer.compress(data[:half]) + packer.flush(zlib.Z_SYNC_FLUSH) + packer.compress(data[half:]) + packer.flush()


def main():
    cases = 0
    for name, data in samples().items():
        for form in ("raw", "zlib", "gzip"):
            for level in (0, 1, 4, 6, 9):
                for bits in (15, 9):
                    # Ours to zlib, which holds no more than the window the stream was made for.
                    packed = run("c", form, level, bits, data)
                    unpacker = zlib.decompressobj(WBITS[form](bits))
                    back = unpacker.decompress(packed) + unpacker.flush()
                    assert back == data and unpacker.eof and not unpacker.unused_data, f"ours {name} {form} {level} {bits}"
                    # zlib to ours.
                    assert run("d", form, level, bits, zlib_pack(form, level, bits, data)) == data, \
                        f"zlib {name} {form} {level} {bits}"
                    cases += 2
        # The gzip module writes a name and a time into its header.
        with open(path("named.gz"), "wb") as raw, gzip.GzipFile("name.txt", "wb", 6, raw, mtime=1234) as packer:
            packer.write(data)
        assert run("d", "gzip", 6, 15, read("named.gz") * 2) == data * 2, f"two members of {name}"
        cases += 1

    # A window of 256 bytes, which only the zlib form of zlib's inflate takes on every version.
    text = samples()["text"]
    assert zlib.decompress(run("c", "zlib", 6, 8, text), 15) == text
    cases += 1

    tool = shutil.which("gzip")
    if tool:
        for name, data in samples().items():
            for level in (1, 6, 9):
                packed = run("c", "gzip", level, 15, data)
                done = subprocess.run([tool, "-dc"], input=packed, capture_output=True, check=True, timeout=120)
                assert done.stdout == data, f"gzip -d of ours, {name} {level}"
                made = subprocess.run([tool, f"-{level}", "-c"], input=data, capture_output=True, check=True, timeout=120)
                assert run("d", "gzip", level, 15, made.stdout) == data, f"ours of gzip, {name} {level}"
                cases += 2
    print(f"interop passed ({cases} cases, zlib {zlib.ZLIB_RUNTIME_VERSION}, gzip {'yes' if tool else 'no'})")


main()
