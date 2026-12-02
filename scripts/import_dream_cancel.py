"""Import a saved Dream Cancel wiki into the standalone guide (Python 3.10+)."""

import argparse
from dataclasses import dataclass, field
from datetime import date
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import quote, unquote, urljoin, urlsplit


WIKI = "https://dreamcancel.com/wiki/"
GAME = "The_King_of_Fighters_XV"
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
ICONS = {
    "db": "1", "dn": "2", "df": "3", "bk": "4", "neutral": "5", "fd": "6",
    "ub": "7", "up": "8", "uf": "9", "qcf": "236", "qcb": "214",
    "hcf": "41236", "hcb": "63214", "dp": "623", "rdp": "421",
    "a": "A", "b": "B", "c": "C", "d": "D", "p": "P", "k": "K",
    "ab": "AB", "ac": "AC", "bc": "BC", "bd": "BD", "cd": "CD",
}


@dataclass
class Node:
    tag: str
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)

    def elements(self, *tags):
        for child in self.children:
            if isinstance(child, Node) and (not tags or child.tag in tags):
                yield child

    def find(self, *tags):
        for child in self.elements():
            if not tags or child.tag in tags:
                yield child
            yield from child.find(*tags)

    def has_class(self, name):
        return name in self.attrs.get("class", "").split()


class WikiParser(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.stack = [Node("root")]
        self.feed(raw)
        self.close()

    def handle_starttag(self, tag, attrs):
        element = Node(tag, dict(attrs))
        self.stack[-1].children.append(element)
        if tag not in VOID:
            self.stack.append(element)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def content(node, mode="plain", omit=()):
    if isinstance(node, str):
        return node
    if (
        node.tag in (*omit, "script", "style", "sup")
        or "display:none" in node.attrs.get("style", "").replace(" ", "").lower()
        or node.has_class("mw-editsection") or node.has_class("tooltiptext")
    ):
        return ""
    if node.has_class("hoveritem") and mode != "variants" and not node.has_class("selected"):
        return ""
    if node.tag == "br":
        return "\n"
    if node.tag == "a" and "/File:" in node.attrs.get("href", ""):
        name = unquote(node.attrs["href"].split("/File:", 1)[1]).split(".")[0].lower()
        if name in ICONS:
            return ICONS[name]
        if name.endswith("hold") and name[:-4] in ICONS:
            return f"[{ICONS[name[:-4]]}]"
    if node.tag == "img":
        return ""
    child_text = "".join(content(child, mode, omit) for child in node.children)
    if node.tag in ("td", "th", "dt", "dd", "li", "div", "p"):
        return child_text + "\n"
    return child_text


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def title_key(value):
    return "".join(
        char.lower() for char in unicodedata.normalize("NFKD", value)
        if char.isascii() and char.isalnum()
    )


def text(node, mode="plain", omit=()):
    return clean(content(node, mode, omit))


def heading(node):
    if node.tag in ("h2", "h3", "h4", "h5", "h6"):
        return node
    if node.has_class("mw-heading"):
        return next(node.elements("h2", "h3", "h4", "h5", "h6"), None)
    return None


def anchor(node):
    headline = next((part for part in node.find("span") if part.has_class("mw-headline")), None)
    return (headline or node).attrs.get("id", "")


def rows(table):
    for child in table.elements("tr", "thead", "tbody", "tfoot"):
        if child.tag == "tr":
            yield list(child.elements("th", "td"))
        else:
            yield from rows(child)


def links(node, base):
    result = []
    for link in node.find("a"):
        href = link.attrs.get("href", "")
        label = text(link)
        if not href or not label or "/File:" in href or link.has_class("new"):
            continue
        url = urljoin(base, href)
        if urlsplit(url).scheme in ("http", "https") and (label, url) not in result:
            result.append((label, url))
    return result


def video_links(node, base):
    result = []
    for label, url in links(node, base):
        if "/user-settings/privacy/" not in url:
            result.append((label, url))
    parts = [node, *node.find("figure", "div", "iframe")]
    for part in parts:
        src = part.attrs.get("data-iframeconfig") or part.attrs.get("data-src") or part.attrs.get("src", "")
        match = re.search(r"(?:youtube(?:-nocookie)?\.com/embed/|youtu\.be/)([\w-]{11})(?![\w-])", src)
        if match:
            url = "https://www.youtube.com/watch?v=" + match[1]
            existing = next((label for label, href in result if match[1] in href), None)
            result = [(label, href) for label, href in result if match[1] not in href]
            caption = next(part.elements("figcaption"), None)
            result.append((existing or (text(caption) if caption else "") or "YouTube", url))
    return result


def compact_rows(table, mode="plain"):
    return [
        values for row in rows(table)
        if any(values := [text(cell, mode) for cell in row])
    ]


def read_capture(path):
    raw = path.read_text(encoding="utf-8-sig")
    name = re.search(r'"wgPageName":"([^"]+)"', raw)
    revision = re.search(r'"wgRevisionId":(\d+)', raw)
    modified = re.search(r'id="footer-info-lastmod"[^>]*>\s*This page was last edited on (\d+) (\w+) (\d+)', raw)
    if not name or not revision or not modified:
        raise ValueError(f"Missing MediaWiki metadata: {path.name}")
    day, month, year = modified.groups()
    month_names = "January February March April May June July August September October November December".split()
    root = WikiParser(raw).stack[0]
    main = next((node for node in root.find("div") if node.has_class("mw-parser-output")), None)
    if main is None:
        raise ValueError(f"Missing wiki content: {path.name}")
    url = WIKI + quote(name[1], safe="/_")
    source = {
        "url": url,
        "revision": int(revision[1]),
        "date": date(int(year), month_names.index(month) + 1, int(day)).isoformat(),
    }
    return unquote(name[1]), source, main


def sections(main):
    current = []
    title = "Introdução"
    section_id = ""
    for node in main.elements():
        head = heading(node)
        if head:
            yield title, section_id, current
            title, section_id, current = text(head), anchor(head), []
        else:
            current.append(node)
    yield title, section_id, current


def paragraphs(nodes):
    for node in nodes:
        candidates = node.elements("li", "dt", "dd") if node.tag in ("ul", "ol", "dl") else [node]
        for candidate in candidates:
            if candidate.tag in ("p", "li", "dt", "dd", "blockquote", "pre"):
                value = (
                    content(candidate).strip() if candidate.tag == "pre"
                    else text(candidate)
                )
                value = re.sub(r"\b(?:link_to_[a-z_]+|insert (?:link|video) here)\b", "", value, flags=re.I).strip()
                if value and value.lower() not in ("placeholder", "tbd", "wip", "-", "—"):
                    yield value


SECTION_LABELS = {
    "Starters": "Inícios de combo", "Light Starters": "Inícios com golpes fracos",
    "Heavy Starters": "Inícios com golpes fortes", "Heavy Starter": "Início com golpe forte",
    "Other Starters": "Outros inícios", "Enders": "Finalizadores", "Beginner Combos": "Combos para começar",
    "Beginner Combo": "Combo para começar", "Rush Auto Combo": "Rush (autocombo)",
    "Gameplay Summary": "Resumo de jogo", "Gameplay Overview": "Resumo de jogo",
    "In a nutshell:": "Em resumo", "Pokes": "Controle de espaço", "Antiair": "Antiaéreos",
    "Anti-air": "Antiaéreos", "Hitconfirms": "Confirmações de acerto", "Frametraps": "Armadilhas de frames",
    "Mixups": "Variações de ataque", "Okizeme": "Pressão na levantada",
    "Safe jumps": "Saltos seguros", "Safe Jumps": "Saltos seguros",
    "External Resources": "Recursos externos", "External Links": "Links e vídeos",
    "Combo Theory": "Teoria de combos", "Combos": "Orientações da lista",
    "Far Standing Normals": "Normais de longe", "Close Standing Normals": "Normais de perto",
    "Crouch Normals": "Normais agachados", "Jump Normals": "Normais aéreos",
    "Command Normals": "Ataques de comando", "Blowback": "Blowback e golpes de sistema",
    "Throws": "Arremessos", "Specials": "Especiais", "Supers": "Supers e Clímax",
}


def section_label(title):
    match = re.fullmatch(r"(\d*(?:\.\d+)?)[ ]+(?:bars?|meter)", title, re.I)
    if match and match[1]:
        cost = float(match[1])
        return f"{cost:g}".replace(".", ",") + (" barra" if cost <= 1 else " barras")
    return SECTION_LABELS.get(title, title.replace("Meterless", "Sem barra"))


def content_sections(page_sections, base):
    result = []
    for title, aid, nodes in page_sections:
        if aid == "Navigation":
            break
        notes = list(paragraphs(nodes))
        tables = [read_table(node) for node in nodes
                  if node.tag == "table" and not node.has_class("noprint") and compact_rows(node)]
        refs = [ref for node in nodes for ref in video_links(node, base)
                if node.tag == "figure" or urlsplit(ref[1]).hostname != "dreamcancel.com"]
        if notes or tables or refs:
            result.append({
                "label": section_label(title), "anchor": aid, "notes": notes,
                "tables": tables, "links": list(dict.fromkeys(refs)),
            })
    return result


def read_table(table):
    caption = next(table.elements("caption"), None)
    return {
        "caption": text(caption) if caption else "",
        "rows": [[{
            "text": text(cell), "header": cell.tag == "th",
            **{key: int(cell.attrs[key]) for key in ("colspan", "rowspan")
               if cell.attrs.get(key, "").isdigit() and 1 < int(cell.attrs[key]) <= 100},
        } for cell in row] for row in rows(table) if row],
    }


MOVE_GROUPS = {
    "Throws": "system", "Command Normals": "command", "Special Moves": "special",
    "Super Special Moves": "super", "Climax Super Special Moves": "super",
    "Climax Super Special Move": "super", "Climax Desperation Move": "super",
    "Climax Super Speical Moves": "super",
}


def move_line(node):
    # Capture adjacent directions as a single motion and keep visible separators.
    return text(node, "command", omit=("dl", "ul", "ol"))


def move_list(nodes):
    moves = []
    category = None
    entries = (entry for node in nodes for entry in (
        node.find("dt", "dd") if node.tag == "dl" else [node]
    ) if entry.tag in ("p", "dt", "dd"))
    for entry in entries:
        line = move_line(entry)
        if line in MOVE_GROUPS:
            category = MOVE_GROUPS[line]
        elif line and category:
            moves.append((category, re.sub(r"\[\s*([1-9])\s*\]", r"[\1]", line)))
    return moves


def frame_tables(page_sections):
    result = []
    group = "Sistema e arremessos"
    category = "system"
    group_names = {name.lower(): name for name in (
        "Far Standing Normals", "Close Standing Normals", "Crouch Normals",
        "Jump Normals", "Command Normals", "Blowback", "Throws", "Rush", "Specials", "Supers"
    )}
    group_names.update({
        "rush moves": "Rush", "command moves": "Command Normals",
        "super special moves": "Supers", "climax super special moves": "Supers",
        "climax super": "Supers", "climax": "Supers",
    })
    for title, aid, nodes in page_sections:
        if aid == "Navigation":
            break
        normalized = title.lower()
        if normalized in group_names:
            group_name = group_names[normalized]
            group = section_label(group_name)
            if "Normals" in group_name:
                category = "command" if group_name == "Command Normals" else "normal"
            elif group_name in ("Blowback", "Throws", "Rush"):
                category = "system"
            else:
                category = "special" if group_name == "Specials" else "super"
        for node in nodes:
            if node.tag != "table":
                continue
            table = list(rows(node))
            header = next((index for index, row in enumerate(table)
                           if len(row) == 11 and text(row[0]) == "Damage" and text(row[3]) == "Startup"), None)
            if header is None:
                continue
            label = table[1][0] if len(table) > 1 and table[1] else node
            parts = list(label.elements("div"))
            left, right = parts[:2] if len(parts) >= 2 else (label, None)
            name = (text(right) if right else "") or title
            command = text(left, "command")
            stats = [[text(cell) for cell in row] for row in table[header + 1:] if len(row) == 11]
            for values in stats:
                if any(value.strip("—-? ") for value in values):
                    result.append((category, group, name, command, aid, values))
    return result


def cost_value(label):
    if label.startswith("½"):
        label = label.replace("½", "0.5", 1)
    if label.strip().lower() == "meterless":
        return 0
    match = re.fullmatch(r"(\d*(?:[.,]\d+)?)(?:\s*(?:bars?|meters?))?", label.strip(), re.I)
    if match and match[1]:
        return float(match[1].replace(",", "."))
    return None


def position_value(label):
    value = label.strip().lower()
    rules = {
        "any": r"anywhere|any position|all positions",
        "corner": r"(?:in |at |the )?corner(?: only)?",
        "mid": r"mid(?:[ -]?screen)?",
        "noncorner": r"(?:no|not in|away from|outside) (?:the )?corner",
        "near": r"near (?:the )?corner",
        "midnear": r"mid[ -]?screen\s*(?:/|or)\s*(?:near|close to) (?:the )?corner",
    }
    return next((key for key, pattern in rules.items() if re.fullmatch(pattern, value)), None)


def combo_entry(command, **metadata):
    if not command or re.fullmatch(
        r"[\s=()—?\-]*(?:placeholder(?: combo)?|dmg|tbd|wip|n/a)?[\s=()—?\-]*", command, re.I
    ):
        return None
    return {"input": command, **{key: value for key, value in metadata.items()
                                if value not in ("", "-", "—", None, [], False) or key == "cost" and value == 0}}


def detailed_combos(page_sections, base):
    result = []
    for title, aid, nodes in page_sections:
        if aid == "Navigation":
            break
        if aid in ("", "Combo_Notation_Guide"):
            continue
        entries = []
        notes = list(paragraphs(nodes))
        refs = [ref for node in nodes if node.tag == "figure" or aid == "External_Links"
                for ref in video_links(node, base)]
        kind = "starter" if "starter" in title.lower() else "ender" if title == "Enders" else None
        for node in nodes:
            if node.tag != "table" or node.has_class("noprint") or not (table := list(rows(node))):
                continue
            columns = [text(cell).lower() for cell in table[0]]
            caption = next(node.elements("caption"), None)
            if "combo" not in columns:
                notes.extend(" · ".join(filter(None, row)) for row in compact_rows(node))
                continue
            for cells in table[1:]:
                row = [text(cell) for cell in cells]
                if len(row) != len(columns):
                    if any(row):
                        notes.append(" · ".join(filter(None, row)))
                    continue
                values = dict(zip(columns, row))
                meter = values.get("meter cost", "")
                fallback = re.match(r"(\d*(?:\.\d+)?)\s+(?:bars?|meter)\b", title, re.I)
                cost = cost_value(meter)
                if cost is None and not meter:
                    if title.startswith("Meterless"):
                        cost = 0
                    elif title == "EX" or title.startswith("EX (Level"):
                        cost = .5
                    elif fallback and "/" not in title:
                        cost = cost_value(fallback[1])
                location = values.get("location") or values.get("position", "")
                combo_cell = cells[columns.index("combo")]
                emphasized = any(text(mark) == values["combo"] for mark in combo_cell.find("b", "strong"))
                entry = combo_entry(
                    values["combo"], type=kind, cost=cost, meter=meter if cost is None else "",
                    position=position_value(location), location=location if not position_value(location) else "",
                    damage=values.get("damage") or values.get("damage/stun"),
                    stun=values.get("stun"), gain=values.get("meter gain") or values.get("meter build"),
                    notes=values.get("notes"), number=values.get("number"), preferred=kind is not None and emphasized,
                    variant=text(caption) if caption else None,
                )
                if entry:
                    entries.append(entry)
        if entries or notes or refs:
            result.append({"label": section_label(title), "anchor": aid, "routes": entries,
                           "notes": notes, "links": list(dict.fromkeys(refs))})
    return result


def quick_combos(page_sections, base):
    result = []
    for title, aid, nodes in page_sections:
        in_quick_section = aid.startswith("Quick_Combo_Reference")
        entries = []
        notes = list(paragraphs(nodes)) if in_quick_section else []
        refs = []
        for node in nodes:
            if node.tag != "table" or node.has_class("noprint"):
                continue
            caption = next(node.elements("caption"), None)
            if not in_quick_section and (caption is None or "Quick Combo Reference" not in text(caption)):
                continue
            columns = None
            for row in rows(node):
                cells = [text(cell) for cell in row]
                if cells and cells[0] == "Meter" and "Combo" in cells:
                    columns = cells
                    continue
                if columns and len(row) == len(columns):
                    named = dict(zip(columns, cells))
                    refs.extend(video_links(row[-1], base) if columns[-1] == "Video" else [])
                    entry = combo_entry(named["Combo"], damage=named.get("Damage"),
                                        cost=cost_value(named["Meter"]), position=position_value(named.get("Position", "")),
                                        notes=named.get("Position"))
                    if entry:
                        entries.append(entry)
                    continue
                if len(row) < 2:
                    continue
                cost = cost_value(cells[0])
                columns_text = [
                    [clean(line) for line in content(cell).strip().splitlines() if clean(line)]
                    for cell in row[1:]
                ]
                commands = next((index for index, lines in enumerate(columns_text)
                                 if any(re.search(r"(?:[1-9][ABCDPK]|\b(?:cl\.|f\.|j\.|CD\b)|[>~])", line, re.I)
                                        for line in lines)), None)
                if commands is None:
                    if any(cells[1:]) and not re.search(r"placeholder|=\s*dmg", " ".join(cells), re.I):
                        notes.append(" · ".join(filter(None, cells)))
                    continue
                commands_column = columns_text[commands]
                for index, command in enumerate(commands_column):
                    if not re.search(r"[1-9][.) ]*[ABCDPK]|\b(?:cl\.|f\.|j\.|CD\b)|[>~]", command, re.I):
                        continue
                    context = [lines[index] for i, lines in enumerate(columns_text)
                               if i != commands and len(lines) == len(commands_column)]
                    dmg = re.search(r"(?:\s*=\s*)?(\d+(?:\s*/\s*\d+)*)\s*dmg\b", command, re.I)
                    extra = next((line for line in context if re.fullmatch(r"=?\s*\d+(?:/\d+)*\s*dmg", line, re.I)), "")
                    if dmg:
                        command, tail = command[:dmg.start()].strip(), command[dmg.end():].strip()
                        if tail:
                            context.append(tail)
                    # These captures used a leading parenthesis as a bullet.
                    if command.startswith("(") and command.count("(") == command.count(")") + 1:
                        command = command[1:].strip()
                    command = command.rstrip(",").strip()
                    description = " · ".join(line for line in context if line != extra)
                    position = next((found for line in context if (found := position_value(line))), None)
                    explicit_ex = bool(re.search(r"\(EX\)|\b[1-9]+(?:AC|BD)\b", command + " " + description, re.I))
                    entry = combo_entry(command, cost=None if cost == 0 and explicit_ex else cost,
                                        position=position, notes=description,
                                        damage=dmg[1] if dmg else re.sub(r"[= ]|dmg", "", extra, flags=re.I))
                    if entry:
                        entries.append(entry)
        if entries or notes or refs:
            result.append({"label": "Referência rápida", "anchor": aid if in_quick_section else "Quick_Combo_Reference", "routes": entries,
                           "notes": notes, "links": list(dict.fromkeys(refs))})
    return result


SYSTEM_TOPICS = {
    "Controls": "Controles e atalhos",
    "Movement": "Movimentação e saltos",
    "Offense": "Ofensiva",
    "Defense": "Defesa",
    "Meters_and_Gauges": "Barras e Modo MAX",
    "Miscellaneous": "Outras mecânicas",
    "FAQ": "Perguntas frequentes",
    "Patch_Notes": "Histórico de patches",
}

ALIASES = {"krohnenmcdougall": "krohnen"}

ORIGINAL = re.compile(r'<script id="guide-data" type="application/json">(.*?)</script>', re.S)
GENERATED = re.compile(r'<script id="dream-data" type="application/json">.*?</script>', re.S)


def import_wiki(captures, fighters):
    pages = {}
    system = {}
    available = {}
    for path in sorted(captures.glob("*.htm*")):
        name, source, main = read_capture(path)
        parts = name.split("/")
        if parts[0] != GAME or len(parts) == 1:
            continue
        base = source["url"]
        page_sections = list(sections(main))
        topic = parts[1]
        if topic in SYSTEM_TOPICS:
            system[topic] = {**source, "title": SYSTEM_TOPICS[topic], "sections": content_sections(page_sections, base)}
            continue
        fighter = title_key(topic)
        profile = pages.setdefault(fighter, {})
        kind = parts[2] if len(parts) > 2 else "Overview"
        if kind in profile:
            raise ValueError(f"Duplicate capture: {name}")
        if kind == "Overview":
            profile[kind] = {
                **source,
                "moves": move_list([node for _, aid, nodes in page_sections if aid == "Movelist" for node in nodes]),
                "sections": content_sections(
                    (section for section in page_sections
                     if section[1] in ("Gameplay_Summary", "Gameplay_Overview", "In_a_nutshell", "In_a_nutshell:")), base
                ),
                "routes": quick_combos(page_sections, base),
            }
        elif kind == "Combos":
            profile[kind] = {**source, "routes": detailed_combos(page_sections, base)}
        elif kind == "Data":
            profile[kind] = {**source, "rows": frame_tables(page_sections)}
        elif kind == "Strategy":
            profile[kind] = {**source, "sections": content_sections(page_sections, base)}
        else:
            raise ValueError(f"Unrecognized capture: {name}")
        available.setdefault(fighter, set()).add(kind)

    matched = {}
    for fighter in fighters:
        name = title_key(fighter["name"])
        key = ALIASES.get(name, name)
        if key not in pages:
            raise ValueError(f"Missing Dream Cancel profile for {fighter['name']}")
        matched[fighter["id"]] = pages[key]
        print(f"{fighter['id']:20} {' '.join(sorted(available[key])):30} "
              f"{len(pages[key].get('Data', {}).get('rows', [])):3} frame rows")
    return {"fighters": matched, "system": [system[topic] for topic in SYSTEM_TOPICS if topic in system]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", type=Path, help="Directory with the saved .htm/.html wiki pages")
    parser.add_argument("--index", type=Path, default=Path(__file__).resolve().parents[1] / "index.html")
    args = parser.parse_args()
    html = args.index.read_text(encoding="utf-8")
    original = ORIGINAL.search(html)
    if not original:
        raise ValueError("Original guide data not found")
    fighters = json.loads(original[1])["fighters"]
    imported = import_wiki(args.captures, fighters)
    encoded = json.dumps(imported, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    block = f'<script id="dream-data" type="application/json">{encoded}</script>'
    if GENERATED.search(html):
        html = GENERATED.sub(lambda _: block, html, count=1)
    else:
        html = html[:original.end()] + "\n" + block + html[original.end():]
    args.index.write_text(html, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
