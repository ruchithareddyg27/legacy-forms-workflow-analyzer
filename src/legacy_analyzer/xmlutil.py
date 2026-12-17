"""Small helpers for namespace-agnostic XML walking.

Legacy files are untrusted input, so all parsing goes through defusedxml (no entity expansion, no external DTDs).
"""

from __future__ import annotations

from collections.abc import Iterator
from xml.etree.ElementTree import Element

from defusedxml import ElementTree as SafeET


def parse_bytes(data: bytes) -> Element:
    return SafeET.fromstring(data)


def local(tag_or_attr: str) -> str:
    """'{namespace}name' or 'prefix:name' -> 'name'."""
    return tag_or_attr.rsplit("}", 1)[-1].rsplit(":", 1)[-1]


def attr(el: Element, name: str, default: str = "") -> str:
    """Attribute by local name, whatever namespace it is in."""
    for key, value in el.attrib.items():
        if local(key) == name:
            return value
    return default


def find_all(root: Element, name: str) -> Iterator[Element]:
    for el in root.iter():
        if isinstance(el.tag, str) and local(el.tag) == name:
            yield el


def parent_map(root: Element) -> dict[Element, Element]:
    return {child: parent for parent in root.iter() for child in parent}
