from app.services.storage_capacity import (
    ensure_storage_capacity,
)


class BoundedCSVWriter:
    """Write CSV text with bounded buffering and disk checks."""

    BUFFER_SIZE = 1024 * 1024

    MAX_CONVERTED_BYTES = 500 * 1024 * 1024

    def __init__(self, file):

        self.file = file

        self.buffer = bytearray()

        self.total_bytes = 0

    def write(self, text: str) -> int:

        data = text.encode("utf-8")

        if (
            self.total_bytes + len(data)
            > self.MAX_CONVERTED_BYTES
        ):
            raise ValueError(
                "Converted Excel data exceeds "
                "the 500 MiB size limit."
            )

        if (
            len(self.buffer) + len(data)
            > self.BUFFER_SIZE
        ):
            self.flush()

        self.total_bytes += len(data)

        if len(data) >= self.BUFFER_SIZE:

            ensure_storage_capacity(len(data))

            self.file.write(data)
            self.file.flush()

        else:
            self.buffer.extend(data)

        return len(text)

    def flush(self):

        if not self.buffer:
            return

        ensure_storage_capacity(
            len(self.buffer)
        )

        self.file.write(self.buffer)
        self.file.flush()

        self.buffer.clear()