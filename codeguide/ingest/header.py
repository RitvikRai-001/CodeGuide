"""Adds a short header, so that a small chunk still says where it belongs.

Without it, the chunk for OAuth2PasswordBearer.__call__ never mentions
"OAuth2PasswordBearer". The search then cannot tell it from other __call__s.

The header is used only for embedding. The LLM and the citations still use the
original text, so the line numbers stay correct.
"""


def make_header(payload):
    """For example: File: fastapi/security/oauth2.py
                    Method: OAuth2PasswordBearer.__call__"""
    lines = [f"File: {payload['file_path']}"]
    if payload["symbol"]:
        kind = payload["symbol_type"].capitalize()
        lines.append(f"{kind}: {payload['symbol']}")
    return "\n".join(lines)


def text_to_embed(payload, with_header):
    if with_header:
        return make_header(payload) + "\n\n" + payload["content"]
    return payload["content"]
