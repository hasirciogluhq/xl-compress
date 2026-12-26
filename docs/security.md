# Security

Input to decompress is treated as hostile. Each row names an attack, what stops it and the test that shows it. The tests
run at -O0, -O2 and -O3. Random and damaged input is a smoke test, not a proof; the package has not been fuzzed with
coverage guidance or reviewed by anyone else.

## What the caller must do

- Pass a limit that the program can afford. `UNLIMITED` is for data the program made itself.
- Bound the time and the input of a stream from the network. Empty blocks and empty gzip members produce no output, so
  the output limit does not stop them; their cost follows the input.
- Treat output as untrusted until the status is `Done`: the checksum comes at the end, and raw DEFLATE has none.
- Do not compress secrets together with text an attacker chooses and then send the result where its size can be seen
  (CRIME, BREACH). No setting of this package prevents that.

## Decompression

| Attack | Defence | Test |
|---|---|---|
| Decompression bomb | A limit on the decoded size; the output grows in steps | `aBombStopsAtTheLimitWithBoundedMemory`, `theOutputLimitIsExact` |
| Over-subscribed or incomplete Huffman code (CVE-2005-2096) | The code is checked before its table is built | `anOverSubscribedSetIsRefused`, `anIncompleteSetIsRefusedExceptOneCodeOfOneBit`, `overSubscribedAndIncompleteDynamicCodesAreCorrupt` |
| Code that needs a table larger than planned (CVE-2005-1849) | Table sizes hold the worst case | `theLargestTableFits` |
| No end-of-block code, bad length lists, too many codes | Refused while the block header is read | `aBlockThatCannotEndIsCorrupt`, `badCodeLengthListsAreCorrupt` |
| Reserved block type or symbol | Refused | `theReservedBlockTypeAndSymbolsAreCorrupt`, `theReservedSymbolsAreBad` |
| Distance before the start of the output | Compared with what exists | `aDistanceBeforeTheStartIsCorrupt` |
| Distance beyond the window, or a zlib header whose window is too small or too large | Compared with the window of this stream | `aDistanceBeyondTheWindowIsCorrupt`, `aZlibStreamMustStayInTheWindowItNames`, `eachZlibStreamHasItsOwnWindow`, `badZlibHeadersAreToldApart` |
| Stored length that disagrees with its complement | Refused | `aStoredLengthThatDisagreesIsCorrupt` |
| Huge gzip name, comment or extra field (CVE-2022-37434) | At most `fieldLimit` bytes of each are kept | `oversizedFieldsStopAtTheLimit` |
| Damaged header or content | Header CRC, CRC-32 or Adler-32, length | `aWrongHeaderCrcIsRefused`, `aWrongChecksumOrLengthIsFound` |
| Endless empty blocks | Work follows the input, memory does not grow | `endlessEmptyBlocksEndWithTheInput` |
| Very many empty gzip members (CVE-2022-30631) | A loop, no recursion | `manyEmptyMembersNeedNoStack` |
| Cut stream taken for a whole one | `finish()` and the whole-buffer functions give `Truncated` | `everyCutStreamIsTruncated` |
| Use after an error, or a reset in the middle of a stream | The error stays until `reset`; `reset` drops all state | `anErrorStaysUntilAReset`, `aResetInTheMiddleOfAStreamIsSafe` |
| Input that makes the decoder panic or stand still (CVE-2004-0797, CVE-2018-12913) | Bounds checks on every path | `randomBytesNeverPanic`, `damagedStreamsNeverPanic` |

## Compression

| Failure | Defence | Test |
|---|---|---|
| Memory error with very many distant matches (CVE-2018-25032) | Symbols and output have separate buffers | `manyDistantMatchesComeBack` |
| Output far larger than the input | A block that does not compress is stored | `dataThatDoesNotCompressGrowsByTheFramingOnly` |
| A distance the peer's window cannot hold | No distance beyond `windowBits` | `noDistanceReachesPastTheWindow`, `aMatchNeverReachesPastTheWindow` |
| Codes that some decoders refuse | A dynamic code always has at least two symbols | `fewerThanTwoSymbolsStillMakeAFullCode` |
