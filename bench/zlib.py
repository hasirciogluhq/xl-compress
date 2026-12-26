"""The numbers of bench/flate.xl for the zlib of the system: python3 bench/zlib.py FILE..."""
import sys
import time
import zlib

RUNS = 7


def measure(work):
    times = []
    for _ in range(RUNS):
        start = time.perf_counter_ns()
        work()
        times.append(time.perf_counter_ns() - start)
    times.sort()
    return times[0], times[RUNS // 2]


def speed(size, nanos):
    return size * 1000 // nanos if nanos else 0


def compare(name, data):
    size = len(data)
    print(f"{name}: {size} bytes")
    for level in (1, 6, 9):
        def pack(level=level):
            packer = zlib.compressobj(level, zlib.DEFLATED, -15)
            return packer.compress(data) + packer.flush()

        packed = pack()
        best, middle = measure(pack)
        unpack_best, unpack_middle = measure(lambda: zlib.decompress(packed, -15, size))
        print(f" level {level}")
        print(f"  zlib  {len(packed):>10} bytes {len(packed) * 100 / size:>5.2f}%   pack {speed(size, best):>5} MB/s "
              f"(middle {speed(size, middle):>5})   unpack {speed(size, unpack_best):>5} MB/s "
              f"(middle {speed(size, unpack_middle):>5})")


print("zlib", zlib.ZLIB_RUNTIME_VERSION)
for path in sys.argv[1:]:
    with open(path, "rb") as file:
        compare(path, file.read())
