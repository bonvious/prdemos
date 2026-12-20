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
- A demo cut off mid-recording, such as one from a crashed server, yields every whole message before the cut, then raises `prd.DemoError`. A partial last message is dropped. Catch `DemoError` to keep what was read.
- A file that isn't zlib data, such as a text file, raises `prd.DemoError` before yielding anything.

For bytes you have already decompressed, use `prd.parse()` instead (see `parser.md`).
