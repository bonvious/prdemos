# reader

## read

```python
prd.read(path, limit=None)
```

Opens a `.PRdemo` file and yields its messages in file order, one typed object per message.

- `path`: path to the demo file, as a `str` or `pathlib.Path`
- `limit`: stop after this many messages. `None` reads to the end. It counts yielded messages, not protocol messages: in the rare case where one protocol message splits into several messages (see `parser.md`), the limit can fall between them.

```python
import prdemos as prd

for msg in prd.read("tracker.PRdemo", limit=10):
    print(msg)
```

### Behavior

- The whole file is read and decompressed when iteration starts, so memory use follows the decompressed size of the demo.
- Messages are parsed one at a time as your code loops over `read()`. Stopping early, for example with `break`, skips parsing the rest.
- A damaged demo yields every whole message before the damage, then raises `prd.DemoError` saying what is wrong and at which byte. A partial last message is dropped. Catch `DemoError` to keep what was read, or let it raise to skip damaged demos.
- The kinds of damage:
  - `data ends mid-message`: the server crashed mid-round. The demo is recorded uncompressed and compressed at round end or at the next server start, so the compressed data is intact but stops partway through the last message.
  - `cut off`: the compressed file itself is cut short, for example when the server died while compressing it.
  - `malformed message`: a message body its parser can't read exactly, with bytes missing or left over. This is how a desync shows: after stray bytes inside the file, every message boundary is in the wrong place.
  - `not a valid zlib stream`: the file isn't a demo at all, such as a text file or one holding only zero bytes. This raises before any message.
- The format has no checksums, so damage is noticed only where the bytes stop fitting the format. Messages just before a detected desync can already hold garbage.
- An intact demo without `RoundEnd` is not an error. That is how a round the server didn't finish looks, not damage to the file.

```python
messages = []
try:
    messages.extend(prd.read("tracker.PRdemo"))
except prd.DemoError as e:
    print(f"damaged, kept {len(messages)} messages: {e}")
```

For bytes you have already decompressed, use `prd.parse()` instead (see `parser.md`).
