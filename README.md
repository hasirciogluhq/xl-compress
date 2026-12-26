# xl-compress

DEFLATE (RFC 1951), zlib (RFC 1950) and gzip (RFC 1952) for [xlang](https://github.com/hasirciogluhq/xlang):
streaming compression and decompression with bounded memory. It depends on the standard library only.

## Install

```
xl pkg install github.com/hasirciogluhq/xl-compress
```

## Whole buffers

```
from "std" import String, Result
from "github.com/hasirciogluhq/xl-compress" import gzip, gunzip

local data = String("hello hello hello")
local packed = gzip(&data, 6)
switch gunzip(&packed, 1024 * 1024) {
    case Result.Ok(text) { }
    case Result.Err(error) { }
}
```

| Function | Result |
|---|---|
| `deflate(data, level)`, `zlibCompress(data, level)`, `gzip(data, level)` | `String` |
| `inflate(data, limit)`, `zlibDecompress(data, limit)`, `gunzip(data, limit)` | `Result<String, DecodeError>` |
| `compress(data, DeflateSettings)` | `String` |
| `decompress(data, InflateSettings)` | `Result<String, DecodeError>` |

`data` is a `*String`. Levels run from 0 (stored blocks only) to 9. Every decoding function takes the largest output it
may make; `UNLIMITED` turns the limit off and is only for data the program made itself.

## Streaming

`Deflater.write` and `Inflater.read` take input in pieces of any size and append at most `room` bytes to a `String`.

```
local deflater = Deflater(deflateSettings(Format.Gzip, 6))
local packed = String()
local used: usize = 0
while true {
    local step = deflater.write(input.asStr()[used..input.length()], &packed, 16384, Flush.Finish)
    used += step.used
    // send `packed`, then packed.clear()
    if step.status == Status.Done { break }
}
```

`Progress` has `used` (input bytes taken), `made` (bytes appended) and `status`:

- `NeedOutput`: the room is full. Call again with the input that was not used and the same flush.
- `NeedInput`: all input was taken. With `Flush.Sync` or `Flush.Full` everything is also out.
- `Done`: the stream has ended. Input that was not used belongs to the caller.

```
local inflater = Inflater(inflateSettings(Format.Gzip))
local out = String()
// for each piece that arrives:
switch inflater.read(piece, &out, 65536) {
    case Result.Ok(step) { }      // give the rest of `piece` again while step.status is NeedOutput
    case Result.Err(error) { }
}
// at the end of the input:
switch inflater.finish() {
    case Option.Some(error) { }   // cut or broken
    case Option.None { }          // whole
}
```

`InflateSettings.limit` bounds the whole decoded size, and `setLimit` sets a new bound, for example for each message.

| Flush | Effect |
|---|---|
| `None` | Collect input; output comes when a block is full. |
| `Sync` | Put out everything taken so far, ending on a byte boundary with `00 00 ff ff`. |
| `Full` | `Sync`, and later data does not refer to earlier data. |
| `Finish` | End the stream. |

Both sides have `reset()` for a new stream. `Inflater.resetKeepWindow()` starts a new stream whose distances may reach
into the data decoded before.

### Messages with a shared context (permessage-deflate, RFC 7692)

- Send: `write` with `Flush.Sync` and remove the last four bytes (`00 00 ff ff`). Call `reset()` after the message when
  there is no context takeover. A second `Sync` with no new data writes nothing, so send an empty message as the single
  byte `0x00`.
- Receive: `setLimit(max)`, `read` the payload, then `read` the four bytes `00 00 ff ff`. When a status is `Done` (the
  sender ended with a final block), call `resetKeepWindow()`. Call `reset()` when there is no context takeover.
- Set `windowBits` in the settings to the negotiated window.

## Errors

`DecodeError` is `Truncated`, `Corrupt`, `Checksum`, `Limit` or `Unsupported`. `Unsupported` is a compression method
other than DEFLATE, a zlib preset dictionary or reserved gzip flags.

## Moving from std/compress

| std | xl-compress |
|---|---|
| `inflate(data, limit)`, `gunzip(data, limit)`, `zlibDecompress(data, limit)` | the same names |
| `deflate(data, level)`, `gzip(data, level)`, `zlibCompress(data, level)` | the same names |
| `CompressError.Invalid` | `DecodeError.Corrupt` |
| `inflateAt(data, start, out, limit, end)` | an `Inflater` with `Format.Raw`: `read(data[start..], ...)`, then `start + used` |

Differences: `gunzip` of empty input is `Truncated` (std gave an empty result), and after the last gzip member only zero
bytes may follow.

## Gzip headers

`DeflateSettings.header` is a `GzipHeader` with `name`, `comment`, `extra`, `modified`, `os`, `text` and `headerCrc`.
`Inflater.header()` gives the header of the member being read. Each text field is kept up to
`InflateSettings.fieldLimit` bytes; a longer one is `Limit`.

## Speed

Measured with `bench/flate.xl` and `bench/zlib.py` on an Apple M-series laptop with other work running, `-O3`, best of
seven runs, level 6, in MB/s of uncompressed data. Figures vary by about 10% between runs. The `std/compress` rows are
from std 1.x, which had it.

| Input | Code | Size | Compress | Decompress |
|---|---|---|---|---|
| 2.0 MB of source text | std/compress | 24.41% | 39 | 231 |
| | xl-compress | 24.42% | 50 | 813 |
| | zlib 1.2.12 | 24.45% | 57 | 1431 |
| 6.0 MB executable | std/compress | 37.59% | 35 | 151 |
| | xl-compress | 37.55% | 42 | 508 |
| | zlib 1.2.12 | 37.60% | 40 | 939 |

A `Deflater` takes about 400 KiB, so keep one and `reset` it for many small messages.

## Security

[docs/security.md](docs/security.md) lists the attacks that are covered and the test for each.

## Tests

`test/run.sh` runs the tests at -O0, -O2 and -O3 and checks both directions against zlib and gzip.

## License

[Apache 2.0](LICENSE)
