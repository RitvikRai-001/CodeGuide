"""Cuts files by their structure: code by function, docs by heading.

The idea: one chunk should hold one complete thing, not half of two things.

1. A small file stays in one piece.
2. In a big code file, each function and method becomes a chunk. A small class
   stays whole. A big class is cut into its methods.
3. In a big docs page, each section becomes a chunk.
4. If one of these is still too big, it is cut by size, like in E0.
"""

import tree_sitter_python
from tree_sitter import Language, Parser

from codeguide.ingest.chunk_naive import cut_into_chunks

PARSER = Parser(Language(tree_sitter_python.language()))


def cut_file(text, source_type, max_tokens, count_tokens):
    """Return the chunks of one file, each with its name and line numbers."""
    lines = text.split("\n")

    if fits(lines, max_tokens, count_tokens):
        parts = [make_part(1, len(lines), None, "file")]
    elif source_type == "code":
        parts = get_code_parts(text, lines, max_tokens, count_tokens)
    else:
        parts = get_docs_parts(lines)

    chunks = []
    for part in parts:
        part_text = "\n".join(lines[part["start"] - 1 : part["end"]])

        # If the part fits, this gives one chunk. If not, it gives several.
        for piece in cut_into_chunks(part_text, max_tokens, count_tokens):
            chunks.append(
                {
                    "content": piece["content"],
                    "start_line": piece["start_line"] + part["start"] - 1,
                    "end_line": piece["end_line"] + part["start"] - 1,
                    "symbol": part["symbol"],
                    "symbol_type": part["type"],
                }
            )
    return chunks


def fits(lines, max_tokens, count_tokens):
    return sum(count_tokens(line) for line in lines) <= max_tokens


def make_part(start, end, symbol, part_type):
    return {"start": start, "end": end, "symbol": symbol, "type": part_type}


# ---------- code ----------


def get_code_parts(text, lines, max_tokens, count_tokens):
    """Find every function and class in the file."""
    tree = PARSER.parse(text.encode("utf-8"))
    parts = []
    next_line = 1  # the first line that is not in any part yet

    for definition in find_definitions(tree.root_node, lines):
        # Lines between two definitions: imports, constants and so on.
        if definition["start"] > next_line:
            parts.append(make_part(next_line, definition["start"] - 1, None, "module"))

        parts.extend(split_class_if_big(definition, lines, max_tokens, count_tokens))
        next_line = definition["end"] + 1

    if next_line <= len(lines):
        parts.append(make_part(next_line, len(lines), None, "module"))
    return parts


def find_definitions(parent, lines):
    """Return the functions and classes directly inside this node."""
    found = []
    for node in parent.children:
        inner = node
        if node.type == "decorated_definition":  # has @something above it
            inner = node.child_by_field_name("definition")

        if inner.type not in ("function_definition", "class_definition"):
            continue

        # tree-sitter counts lines from 0. We count from 1.
        start = node.start_point[0] + 1
        while start > 1 and lines[start - 2].strip().startswith("#"):
            start -= 1  # keep the comments just above it

        found.append(
            {
                "start": start,
                "end": node.end_point[0] + 1,
                "name": inner.child_by_field_name("name").text.decode("utf-8"),
                "node": inner,
            }
        )
    return found


def split_class_if_big(definition, lines, max_tokens, count_tokens):
    """A function or small class is one part. A big class becomes several."""
    start, end, name = definition["start"], definition["end"], definition["name"]

    if definition["node"].type == "function_definition":
        return [make_part(start, end, name, "function")]

    if fits(lines[start - 1 : end], max_tokens, count_tokens):
        return [make_part(start, end, name, "class")]

    parts = []
    next_line = start
    body = definition["node"].child_by_field_name("body")
    for method in find_definitions(body, lines):
        if method["start"] > next_line:
            parts.append(make_part(next_line, method["start"] - 1, name, "class"))
        full_name = f"{name}.{method['name']}"
        parts.append(make_part(method["start"], method["end"], full_name, "method"))
        next_line = method["end"] + 1

    if next_line <= end:
        parts.append(make_part(next_line, end, name, "class"))
    return parts


# ---------- docs ----------


def get_docs_parts(lines):
    """Start a new part at every heading that has some text above it."""
    parts = []
    path = []            # headings we are inside, like ["CORS", "Wildcards"]
    start = 1
    has_text = False     # does the current part have more than headings?
    in_code = False      # inside a ``` block, "# ..." is a comment, not a heading

    for number, line in enumerate(lines, start=1):
        if line.strip().startswith("```"):
            in_code = not in_code

        level = 0 if in_code else get_heading_level(line)
        if level == 0:
            if line.strip():
                has_text = True
            continue

        if has_text:
            parts.append(make_part(start, number - 1, " > ".join(path), "section"))
            start = number
            has_text = False

        title = line.lstrip("#").split("{ #")[0].strip()
        path = path[: level - 1] + [title]

    parts.append(make_part(start, len(lines), " > ".join(path), "section"))
    return parts


def get_heading_level(line):
    """'## Title' gives 2. A normal line gives 0."""
    level = len(line) - len(line.lstrip("#"))
    if 1 <= level <= 6 and line[level : level + 1] == " ":
        return level
    return 0
