# NOTE-003: demo_analyzer performance notes

Analysis of the `pr-demo-analyzer` project (`demo_analyzer` package) for performance bottlenecks.

## Critical

### StringField reads one byte at a time
`demo_analyzer/serializers/fields.py:127-145`

```python
# fmt: off
while True:
    val = buffer.read(1)[0]
    if val == 0:
        break
    slist.append(chr(val))
return ''.join(slist)
# fmt: on
```

A 100-char string = 100 Python function calls + 100 list appends + join. Should scan for null terminator in one C-level operation (`bytes.find(b'\x00')`).

### type_to_serializer creates dict on every call
`demo_analyzer/messages.py:237-265`

```python
# fmt: off
def type_to_serializer(msg_type):
    return {
        MessageTypes.SERVER_DETAILS: ServerDetails,
        # ... 20+ entries ...
    }[msg_type]
# fmt: on
```

63k messages = 63k dict allocations. Should be a module-level constant.

## Medium

### Dynamic getattr per field per message
`demo_analyzer/serializers/serializers.py:119-129`

`getattr(self, f'validate_{field_name}', None)` does string formatting + attribute lookup on every field of every message.

### FlagsField iterates all members
`demo_analyzer/serializers/fields.py:166-170`

Dict comprehension over all flag members even if few are set. For 16-bit flags = 15+ bitwise checks per field.

### Full file loaded before decompression
`demo_analyzer/helpers.py:96-99`

`f.read()` loads entire compressed file, then `decompress()` creates decompressed copy. 2x peak memory.

## Low

### ListSerializer append loop
`demo_analyzer/serializers/serializers.py:155-162`

`ret.append()` in tight loop. Minor for small lists, adds up for large ones.

### DataView.getvalue slice copy
`demo_analyzer/helpers.py:54-60`

`self._buffer[start:end]` creates a full copy of the slice.
