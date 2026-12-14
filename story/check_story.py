"""Check numbers in visible static HTML text against the sibling data snapshot."""

import argparse
import json
import re
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from html.parser import HTMLParser
from pathlib import Path

INVISIBLE = {"head", "script", "style", "template", "noscript"}
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
BLOCK = set("address article aside blockquote br dd div dl dt fieldset figcaption figure "
            "footer form h1 h2 h3 h4 h5 h6 header hr li main nav ol p section table "
            "tbody td th thead tr ul".split())
MONTH = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
         r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
WHITELIST = re.compile(
    rf"(?P<date>\b\d{{4}}-\d{{2}}-\d{{2}}\b"
    rf"|\b{MONTH}\.?\s+\d{{1,2}}(?:[–-]\d{{1,2}})?(?:,?\s+\d{{4}})?\b"
    rf"|\b\d{{1,2}}\s+{MONTH}\b)"
    r"|(?P<time>\b(?:[01]?\d|2[0-3]):[0-5]\d(?::[0-5]\d)?\b)"
    r"|(?P<year>(?<![$.\-−])\b(?:1968|2026)\b(?![.,]\d|\s*%))"
    r"|(?P<label>\b(?:ECON\s+630(?:-02)?|Part\s+[12]|py-profiles-1|"
    r"v\d+\.\d+(?:\.\d+)?|S[1-5]n?|R[1-3]|T(?:1[0-6]|[1-9])|Q(?:10|[1-9])|"
    r"D(?:2[0-8]|1\d|[1-9])|[LC]\d+|Powerwall\s+3|Qwen3\.5-9B)\b)"
    r"|(?P<citation>§\s*4\.17\.(?:5\.1\b|3\(g\)))",
    re.IGNORECASE,
)
NUMBER = re.compile(
    r"(?:[+\-−]\$\s*|(?:\$\s*)?[+\-−]?)"
    r"(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)"
    r"(?:[eE][+\-−]?\d+)?(?:\s*%)?"
)


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.parts = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        style = attrs.get("style") or ""
        hidden = (tag in INVISIBLE or "hidden" in attrs
                  or re.search(r"(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\b",
                               style, re.IGNORECASE))
        if tag in BLOCK:
            self.parts.append(" ")
        if tag not in VOID:
            self.stack.append((tag, bool(hidden) or self.hidden))

    def handle_startendtag(self, tag, attributes):
        self.handle_starttag(tag, attributes)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break
        if tag in BLOCK:
            self.parts.append(" ")

    @property
    def hidden(self):
        return bool(self.stack and self.stack[-1][1])

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def numeric_values(node, path=""):
    if isinstance(node, dict):
        for key, value in node.items():
            if key != "sources":
                yield from numeric_values(value, f"{path}.{key}" if path else key)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from numeric_values(value, f"{path}[{index}]")
    elif isinstance(node, Decimal):
        yield node, path


def lookup(data):
    result = defaultdict(list)
    for value, path in numeric_values(data):
        for percent, scaled in ((False, value), (True, value * 100)):
            for rounded in {scaled, *(scaled.quantize(Decimal(1).scaleb(-digits),
                                                      rounding=ROUND_HALF_UP)
                                      for digits in (0, 1, 2))}:
                result[percent, rounded].append(path)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    args = parser.parse_args()
    data_path = Path(__file__).resolve().with_name("data.json")
    data = json.loads(data_path.read_text(encoding="utf-8"),
                      parse_float=Decimal, parse_int=Decimal)
    matches = lookup(data)
    html = VisibleText()
    html.feed(args.html.read_text(encoding="utf-8"))
    html.close()
    visible = "".join(html.parts)

    unmatched = 0
    position = 0
    for special in WHITELIST.finditer(visible):
        unmatched += check_numbers(visible[position:special.start()], matches)
        print(f"{special.group()}\t{special.lastgroup} (whitelisted)")
        position = special.end()
    unmatched += check_numbers(visible[position:], matches)
    print(f"{unmatched} unmatched number(s)")
    return int(unmatched > 0)


def check_numbers(text, matches):
    unmatched = 0
    for token in NUMBER.finditer(text):
        raw = token.group()
        value = Decimal(re.sub(r"[$,%\s]", "", raw.replace("−", "-")))
        paths = matches[raw.endswith("%"), value]
        if paths:
            preview = ", ".join(paths[:3])
            if len(paths) > 3:
                preview += f" (+{len(paths) - 3} more)"
            print(f"{raw}\tdata.json {preview}")
        else:
            print(f"{raw}\tUNMATCHED")
            unmatched += 1
    return unmatched


if __name__ == "__main__":
    raise SystemExit(main())
