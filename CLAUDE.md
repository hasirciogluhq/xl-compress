# xl-compress

- `src/index.xl` is the facade. `src/flate` is DEFLATE, `src/container` the zlib and gzip framing parts,
  `src/inflater.xl` and `src/deflater.xl` the streams, `src/whole.xl` the whole-buffer functions.
- Code MUST NOT import `std/compress` or a name the `std` index takes from it; only `bench` MAY, to compare.
- A whole-buffer function MUST run on the streaming code.
- A decode MUST stay bounded; a bounds check or limit MUST NOT be removed for speed.
- An `@test` function that uses something under `#if test` MUST stand inside that block too.
- A module a test needs MUST be imported so that a build without tests still compiles; `test/interop` checks it.
- A claim in `docs/security.md` MUST name a test that shows it.
- A speed change MUST be measured with `bench/flate.xl`.
- `test/run.sh` MUST pass before a push.
- Commits go to `main`, in the Conventional Commits form.
