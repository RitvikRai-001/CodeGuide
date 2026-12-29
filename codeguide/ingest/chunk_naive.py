"""The simplest way to cut files: fill a chunk with lines until it is full.

It does not know where a function starts or ends, so it can cut one in half.
That is on purpose. This is the weak version that later versions must beat.
"""


def cut_into_chunks(text, max_tokens, count_tokens):
    """Return a list of chunks, each with its text and line numbers."""
    chunks = []
    lines = []       # lines in the chunk we are filling now
    tokens = 0       # how full it is
    start_line = 1   # where it began
    end_line = 1     # where it ends

    for line_number, line in enumerate(text.split("\n"), start=1):
        for piece in split_long_line(line, max_tokens, count_tokens):
            piece_tokens = count_tokens(piece)

            # No room left, so finish this chunk and start a new one.
            if lines and tokens + piece_tokens > max_tokens:
                add_chunk(chunks, lines, start_line, end_line)
                lines = []
                tokens = 0

            if not lines:
                start_line = line_number

            lines.append(piece)
            tokens += piece_tokens
            end_line = line_number

    add_chunk(chunks, lines, start_line, end_line)
    return chunks


def add_chunk(chunks, lines, start_line, end_line):
    text = "\n".join(lines)
    if text.strip():  # ignore chunks that are only blank lines
        chunks.append({"content": text, "start_line": start_line, "end_line": end_line})


def split_long_line(line, max_tokens, count_tokens):
    """Almost every line fits. If one does not, keep halving it until it does."""
    if count_tokens(line) <= max_tokens or len(line) < 2:
        return [line]
    middle = len(line) // 2
    left = split_long_line(line[:middle], max_tokens, count_tokens)
    right = split_long_line(line[middle:], max_tokens, count_tokens)
    return left + right
