import json
import logging

logger = logging.getLogger(__name__)


def format_transcription(raw_transcription: str) -> str:
    """
    Convert raw transcription to formatted {Speaker}: {Text} format.

    Attempts to parse as JSON first (array of objects or concatenated objects).
    Falls back to plain text if not valid JSON.
    """
    if not raw_transcription:
        return ""

    # Try parsing as JSON
    try:
        # Try as JSON array
        data = json.loads(raw_transcription)
        return _format_from_json(data)
    except json.JSONDecodeError:
        pass

    # Try parsing as concatenated JSON objects
    try:
        objects = []
        decoder = json.JSONDecoder()
        idx = 0
        text = raw_transcription
        while idx < len(text):
            while idx < len(text) and text[idx].isspace():
                idx += 1
            if idx >= len(text):
                break
            obj, end = decoder.raw_decode(text, idx)
            objects.append(obj)
            idx = end

        if objects:
            return _format_from_json(objects)
    except json.JSONDecodeError:
        pass

    # Fall back to plain text (return as-is)
    logger.warning("Could not parse transcription as JSON, returning raw text")
    return raw_transcription


def _format_from_json(data) -> str:
    """Format JSON data as {Speaker}: {Text} lines."""
    lines = []

    # Handle array
    if isinstance(data, list):
        for item in data:
            line = _format_item(item)
            if line:
                lines.append(line)
    # Handle single object
    elif isinstance(data, dict):
        # Check if object has a "transcript" field with array of items
        if "transcript" in data and isinstance(data["transcript"], list):
            for item in data["transcript"]:
                line = _format_item(item)
                if line:
                    lines.append(line)
        else:
            line = _format_item(data)
            if line:
                lines.append(line)

    return "\n".join(lines)


def _format_item(item) -> str:
    """Format a single item as {Speaker}: {Text}."""
    if not isinstance(item, dict):
        return ""

    # Try common field names for speaker
    speaker = (
        item.get("speaker") or
        item.get("Speaker") or
        item.get("name") or
        item.get("Name") or
        item.get("person") or
        item.get("Person") or
        "Unknown"
    )

    # Try common field names for text
    text = (
        item.get("text") or
        item.get("Text") or
        item.get("message") or
        item.get("Message") or
        item.get("content") or
        item.get("Content") or
        ""
    )

    if text:
        return f"{speaker}: {text}"

    return ""
