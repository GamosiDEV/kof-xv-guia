"""Build the offline pt-BR text map from an unpacked Argos en–pt model."""

import argparse
import json
from pathlib import Path
import re


BLOCK = '<script id="{id}" type="application/json">'
BODY = re.compile(r"<script id=\"([\w-]+)\" type=\"application/json\">(.*?)</script>", re.S)
EXACT = {
    "": "", "-": "", "—": "", "N/A": "Não se aplica", "TBD": "", "WIP": "",
    "Frame Data": "Dados de frames", "Normal Moves": "Golpes normais",
    "Meter": "Barras", "Meter cost": "Custo em barras", "Meter Gain": "Ganho de barra",
    "Damage": "Dano", "Stun": "Atordoamento", "Location": "Posição", "Notes": "Observações",
    "Position": "Posição", "Video": "Vídeo", "Videos": "Vídeos", "Other": "Outros",
    "Overview": "Visão geral", "Pros": "Pontos fortes", "Cons": "Pontos fracos",
    "Pokes": "Controle de espaço", "Neutral": "Jogo neutro", "Movement": "Movimentação",
    "Mix-ups": "Variações de ataque", "Approaches": "Aproximação", "Blockstrings": "Sequências na defesa",
    "Setups": "Preparações", "Pressure": "Pressão", "Rushdown": "Pressão de perto",
    "Defense": "Defesa", "Offense": "Ofensiva", "Point": "Primeiro do time",
    "Middle": "Segundo do time", "Anchor": "Último do time", "Team Position": "Posição no time",
    "Mid": "Médio", "Low": "Baixo", "High": "Alto", "Overhead": "Acerta defesa agachada",
    "Hard Knockdown": "Queda sem recuperação rápida", "Soft Knockdown": "Queda com recuperação rápida",
    "Crumple": "Desaba em pé", "Unblockable": "Indefensável", "Wall Splat": "Rebate na parede",
    "command": "ataque de comando", "Command": "Ataque de comando",
    "special": "especial", "Special": "Especial", "super": "super", "Super": "Super",
    "advanced": "super MAX", "climax": "Clímax", "Climax": "Clímax",
    "Anywhere": "Qualquer posição", "Corner": "No canto", "Midscreen": "Meio da tela",
    "Corner Only": "Só no canto", "No Corner": "Fora do canto",
    "Low Confirm": "Confirmação de golpe baixo", "Low confirm": "Confirmação de golpe baixo",
    "Heavy Starter": "Início com golpe forte", "Light Starter": "Início com golpe fraco",
    "Launcher Starter": "Início que lança o adversário", "Quick MAX": "MAX rápido",
    "EX": "EX", "DLC": "DLC", "MAX": "MAX", "CD": "CD", "OTG": "OTG", "Rush": "Rush",
    "Safejumps": "Saltos seguros", "Okizeme": "Pressão na levantada",
    "Standard low light confirm.": "Confirmação padrão com golpes fracos começando por um golpe baixo.",
    "Standard light starter.": "Início padrão com golpe fraco.",
    "Standard heavy starter.": "Início padrão com golpe forte.",
    "Standard low confirm.": "Confirmação padrão de golpe baixo.",
    "Standard jump-in starter.": "Início padrão com um ataque de salto.",
    "General Notes": "Observações gerais", "General Notes:": "Observações gerais",
    "General Gameplan": "Plano de jogo", "Damage Scaling": "Redução de dano em combos",
    "Counterplay": "Como enfrentar", "Punishes": "Punições", "Reversals": "Reversões",
    "Placeholders": "", "Placeholder": "",
    "Input Priority": "Prioridade dos comandos",
    "Full Screen Projectile": "Projétil que atravessa a tela",
    "Active Until On Ground": "Ativo até tocar o chão",
    "Advanced, Climax": "Super MAX, Clímax",
    "advanced, climax": "super MAX, Clímax",
    "Not applicable": "Não se aplica",
    "½ Meter": "½ barra",
    "Ever wondered why no one uses her supers? Let both hits of 6B hit in both cases. 1250/1500MAX":
        "Deixe os dois acertos de 6B entrarem nos dois casos. Medidor do Modo MAX de 1250 ou 1500.",
    "Overhead, 2nd Character. For '623A > 214236CD', I recommend using the following shortcut: '632146C > 236CD'. Doesn't work on Meitenkun or Chris.":
        "Golpe que acerta defesa agachada. Use com o segundo lutador do time. Para 623A > 214236CD, a fonte sugere o atalho 632146C > 236CD. Não funciona contra Meitenkun ou Chris.",
    "Overhead, 3rd Character. Doesn't work on Meitenkun or Chris.":
        "Golpe que acerta defesa agachada. Use com o último lutador do time. Não funciona contra Meitenkun ou Chris.",
    "EX Cling to Mamahaha can crossup crouching opponent, after the 1st hit of clC.":
        "Cling to Mamahaha EX pode cruzar e acertar o adversário agachado após o primeiro acerto de cl.C.",
    "Standard low light confirm. Go-to confirm due to the reliability.":
        "Confirmação padrão com golpes fracos começando baixo. É a opção mais confiável.",
    "Standard low light confirm. Small damage but very reliable.":
        "Confirmação padrão com golpes fracos começando baixo. Causa pouco dano e é bastante confiável.",
    "Standard low light confirm. Can be replaced with 2B > cl.B > 2A > 2A for more damage.":
        "Confirmação padrão com golpes fracos começando baixo. Para causar mais dano, você pode substituir por 2B > cl.B > 2A > 2A.",
    "Standard low light confirm. (Some combos allow a third '2B').":
        "Confirmação padrão com golpes fracos começando baixo. Alguns combos permitem um terceiro 2B.",
}

TERMS = {
    "point blank": "very close", "point-blank": "very close", "antiair": "anti-air",
    "jump-in": "jump attack", "jump in": "jump attack", "whiffs": "misses",
    "whiff": "miss", "whiffing": "missing", "ender": "finisher", "enders": "finishers",
    "meterless": "without spending any bars", "pokes": "attacks that control space",
    "oki": "wake-up pressure", "dmg": "damage", "hitconfirm": "hit confirmation",
    "cancelable": "can be canceled", "cancellable": "can be canceled",
    "midscreen": "in the middle of the screen", "crossup": "side-switching attack",
    "blockstun": "block stun", "hitstun": "hit stun", "raw super": "super used alone",
    "meter gain": "bar gain", "meter cost": "bar cost", "guard damage": "guard damage",
    "hop": "short jump", "hops": "short jumps", "hyper hop": "fast short jump",
    "juggle": "air combo", "juggles": "air combos", "frametrap": "timing trap",
    "frametraps": "timing traps", "startup": "startup frames",
    "on hit": "when it hits", "on block": "when guarded",
    "corner carry": "push toward the corner", "hard knockdown": "knockdown without quick recovery",
    "soft knockdown": "knockdown with quick recovery", "punish": "punish recovery",
}

POST = {
    "ecrã": "tela", "ecrãs": "telas", "contacto": "contato", "facto": "fato",
    "activação": "ativação", "projectil": "projétil", "projécteis": "projéteis",
    "projectéis": "projéteis", "projectétil": "projétil", "combo inicial": "início de combo",
    "taxa de quadros": "frames", "atordoamento do bloco": "atordoamento na defesa",
    "atordoamento do bloqueio": "atordoamento na defesa", "golpe de comando": "ataque de comando",
    "modo rápido": "MAX rápido", "combinação": "combo", "combinações": "combos",
    "barras de medidor": "barras", "despertar": "levantada", "definições de jogo": "configurações do jogo",
    "o inicializador": "o início", "inicializadores": "inícios de combo",
    "ponto em branco": "curta distância", "nocaute duro": "queda sem recuperação rápida",
    "nocaute suave": "queda com recuperação rápida", "quadros": "frames", "quadro": "frame",
    "lúpulo": "salto curto", "lúpulos": "saltos curtos", "salto hiper": "super salto", "hiper salto": "super salto",
    "bolas de fogo": "projéteis", "bola de fogo": "projétil", "movimentos especiais": "golpes especiais",
    "movimento especial": "golpe especial", "ataques leves": "golpes fracos", "ataque leve": "golpe fraco",
    "ataques pesados": "golpes fortes", "ataque pesado": "golpe forte",
    "atordoamento do acerto": "atordoamento ao acertar", "atordoamento de acerto": "atordoamento ao acertar",
    "malabarismo": "combo aéreo", "inicialização": "início", "em hit": "ao acertar",
    "quick max": "MAX rápido", "quick mode": "MAX rápido", "max mode": "Modo MAX",
    "hit": "acerto", "hits": "acertos", "final hit": "último acerto", "first hit": "primeiro acerto",
    "startup": "início", "corner": "canto", "midscreen": "meio da tela", "rushdown": "pressão de perto",
    "starter": "início de combo", "starters": "inícios de combo", "ender": "finalizador",
    "light confirm": "confirmação com golpes fracos", "heavy confirm": "confirmação com golpes fortes",
    "light starter": "início com golpe fraco", "heavy starter": "início com golpe forte",
    "overhead": "golpe que acerta defesa agachada", "whiff": "passar sem acertar",
    "jump in": "ataque no salto", "jump attack": "ataque no salto",
    "blockstring": "sequência na defesa", "blockstrings": "sequências na defesa",
    "frame trap": "armadilha de frames", "knockback": "recuo ao acertar",
    "outpoke": "controlar melhor a distância contra",
    "meaty": "na levantada", "hurtbox": "área vulnerável", "hitbox": "área de acerto",
    "hitboxes": "áreas de acerto", "mixup": "variação de ataque", "mixups": "variações de ataque",
    "crossup": "ataque que cruza", "scaling": "redução de dano no combo",
    "overload": "sobrecarga", "sobrecarga quase instantânea": "golpe alto quase instantâneo",
    "defesa cruzada": "defesa agachada", "bloqueio cruzado": "defesa agachada",
    "bloqueio de corte": "defesa agachada", "bloqueio de estado": "defesa em pé",
    "bloqueio padrão": "defesa em pé", "bloqueio stand": "defesa em pé",
    "startup frames": "frames de início", "frames de arranque": "frames de início",
    "combos pesados": "combos com golpes fortes", "confirmação padrão de baixa luz": "confirmação padrão com golpes fracos começando baixo",
    "confirmar luz baixa padrão": "confirmação padrão com golpes fracos começando baixo",
    "personagem rushdown": "personagem de pressão de perto", "luz baixa confirma": "a confirmação começa com golpes fracos baixos",
}

FRAME_TERMS = {
    "on landing": "ao aterrissar", "landing": "aterrissagem", "after landing": "após aterrissar",
    "full body": "corpo inteiro", "lower body": "parte inferior do corpo", "upper body": "parte superior do corpo",
    "projectile invincibility": "invulnerabilidade a projéteis",
    "throw invulnerability": "invulnerabilidade a arremessos", "armor": "armadura",
    "earliest ab cancel": "cancelamento em AB no primeiro momento possível",
    "stand block": "defesa em pé", "crouch block": "defesa agachada",
    "standing": "em pé", "crouch": "agachado", "first hit": "primeiro acerto", "last hit": "último acerto",
    "1st hit": "primeiro acerto", "2nd hit": "segundo acerto", "2nd last hit": "penúltimo acerto",
    "min": "mínimo", "maximum range": "alcance máximo", "max range": "alcance máximo",
    "close range": "alcance curto", "close": "de perto", "to": "a", "non-tech": "sem recuperação rápida",
    "tech": "com recuperação rápida", "frames": "frames", "frame": "frame",
    "advanced": "super MAX", "climax": "Clímax",
}

PART_PATTERN = re.compile(
    r"(?<!\w)(?:\[[1-9]\])?(?:cl\.?|cr\.?|st\.?|[fjhc]\.)?\d{1,9}[ABCDPKX]{0,6}(?!\w)"
    r"|(?<!\w)(?:cl\.?|cr\.?|st\.?|[fjhc]\.)[ABCDPKX]{1,3}(?!\w)"
    r"|(?<!\w)(?:[ABCDPKX]{1,4}|[A-Z]{2,5}\d+)(?!\w)"
)


def replace_terms(text, entries):
    pattern = r"(?<!\w)(?:" + "|".join(re.escape(key) for key in sorted(entries, key=len, reverse=True)) + r")(?!\w)"
    return re.sub(pattern, lambda match: entries[match[0].lower()], text, flags=re.I)


def game_terms(fighters):
    names = {fighter["name"] for fighter in fighters}
    for fighter in fighters:
        for kind, name, *_ in fighter["moves"]:
            if kind in {"special", "super", "command"} and len(name) >= 4:
                name = re.sub(r"\s+\((?:MAX|EX|[A-D])[^)]*\)\s*$", "", name)
                if len(name) >= 4:
                    names.add(name)
    names.update(("Quick MAX", "Shatter Strike", "Advance Strike", "Dream Cancel", "Blowback", "KOF XV"))
    return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(name) for name in sorted(names, key=len, reverse=True)) + r")(?!\w)", re.I)


def translatable(text):
    if not isinstance(text, str) or not text:
        return False
    rest = PART_PATTERN.sub("", text)
    return bool(re.search(r"[a-zA-Z]{2,}", rest))


def get_strings(fighters, captures):
    def sections(sections):
        for section in sections:
            yield section.get("label")
            yield from section.get("notes", [])
            for table in section.get("tables", []):
                if isinstance(table, dict):
                    yield table["caption"]
                    for row in table["rows"]:
                        yield from (cell["text"] for cell in row)
                else:
                    for row in table:
                        yield from row
            for route in section.get("routes", []):
                for field in ("notes", "location", "meter", "damage", "stun", "gain"):
                    yield route.get(field)
                yield from route.get("flags", [])
                if route.get("type") == "tip":
                    yield route["input"]

    for fighter in fighters:
        for row in fighter["moves"]:
            yield from row[3:10]
        for edition in fighter["catalog"]:
            yield from sections(edition["sections"])
        profile = captures["fighters"][fighter["id"]]
        for page in profile.values():
            yield from sections(page.get("sections", []))
            yield from sections(page.get("routes", []))
        for *_, values in profile["Data"]["rows"]:
            yield from values
    for page in captures["system"]:
        yield from sections(page["sections"])


def split_protected(text, terminology):
    spans = sorted([*PART_PATTERN.finditer(text), *terminology.finditer(text)], key=lambda m: (m.start(), -m.end()))
    chunks = []
    offset = 0
    for span in spans:
        if span.start() < offset:
            continue
        chunks.append(text[offset:span.start()])
        chunks.append(span[0])
        offset = span.end()
    chunks.append(text[offset:])
    return chunks


def translate_missing(missing, model, terminology, device, on_batch):
    import ctranslate2
    import sentencepiece

    sp = sentencepiece.SentencePieceProcessor(model_file=str(model / "sentencepiece.model"))
    engine = ctranslate2.Translator(str(model / "model"), device=device, compute_type="int8", intra_threads=6)

    def translate(texts):
        encoded = sp.encode([replace_terms(text, TERMS) for text in texts], out_type=str)
        results = engine.translate_batch(encoded, beam_size=1, max_batch_size=3000, batch_type="tokens",
                                         max_input_length=510, max_decoding_length=580)
        return [decoded.replace("▁", " ").strip() for decoded in sp.decode([result.hypotheses[0] for result in results])]

    for i in range(0, len(missing), 96):
        batch = missing[i:i + 96]
        phrases = [split_protected(text, terminology) for text in batch]
        marks = [[f"ZXQ{chr(65 + index // 26)}{chr(65 + index % 26)}QXZ" for index in range(len(chunks) // 2)]
                 for chunks in phrases]
        masked = ["".join(chunk if index % 2 == 0 else keys[index // 2] for index, chunk in enumerate(chunks))
                  for chunks, keys in zip(phrases, marks)]
        results = translate(masked)
        fallback = {}
        repaired = {}
        for original, chunks, keys, translated in zip(batch, phrases, marks, results):
            if not translated or any(translated.count(key) != 1 for key in keys):
                fallback[original] = chunks
                continue
            for key, chunk in zip(keys, chunks[1::2]):
                translated = translated.replace(key, chunk)
            repaired[original] = translated
        fragments = sorted({chunk.strip() for chunks in fallback.values() for chunk in chunks[::2] if translatable(chunk)})
        if fragments:
            fragment_map = dict(zip(fragments, translate(fragments)))
            for original, chunks in fallback.items():
                repaired[original] = "".join(
                    chunk.replace(chunk.strip(), fragment_map[chunk.strip()], 1)
                    if index % 2 == 0 and chunk.strip() in fragment_map else chunk
                    for index, chunk in enumerate(chunks)
                )
        restored = {original: replace_terms(value, POST) for original, value in repaired.items()}
        on_batch(restored, i + len(batch))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="Unpacked Argos English–Portuguese 1.9 model directory")
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--index", type=Path, default=Path(__file__).resolve().parents[1] / "index.html")
    parser.add_argument("--device", choices=["cpu","cuda"], default="cpu")
    parser.add_argument("--collect-only", action="store_true", help="Update the translation cache without changing the site")
    args = parser.parse_args()
    snapshot = args.index.read_text(encoding="utf-8")
    blocks = dict(BODY.findall(snapshot))
    fighters = json.loads(blocks["guide-data"])["fighters"]
    captures = json.loads(blocks["dream-data"])
    existing = json.loads(blocks.get("guide-pt", "{}"))
    cached = json.loads(args.cache.read_text(encoding="utf-8")) if args.cache.exists() else {}
    existing.update(cached)
    existing.update(EXACT)
    strings = {text for text in get_strings(fighters, captures) if translatable(text)}
    missing = sorted(strings.difference(existing))
    print(f"{len(missing)} de {len(strings)} textos precisam de tradução.", flush=True)

    def save_batch(translated, count):
        existing.update(translated)
        args.cache.write_text(json.dumps(existing, ensure_ascii=False), encoding="utf-8")
        print(f"{count}/{len(missing)}", flush=True)

    if missing:
        translate_missing(missing, args.model, game_terms(fighters), args.device, save_batch)
    if args.collect_only:
        return
    # Prefer literal substitutions in frame data when the glossary covers the whole cell.
    frame_values = {value for profile in captures["fighters"].values()
                    for *_, stats in profile["Data"]["rows"] for value in stats}
    translations = {}
    for key in sorted(strings | EXACT.keys()):
        value = existing[key]
        if key in frame_values and key not in EXACT:
            literal = replace_terms(key, FRAME_TERMS)
            residue = replace_terms(key, dict.fromkeys(FRAME_TERMS, ""))
            if not re.search(r"\b[a-zA-Z]{2,}\b", residue.replace("HKD","").replace("SKD","")):
                value = literal
        value = re.sub(r"\s+", " ", value.replace("▁", " ")).strip()
        value = re.sub(r"(?<!\d)([+−-])\s+(?=\d)", r"\1", value) if key in frame_values else value
        translations[key] = replace_terms(value, POST)
    encoded = json.dumps(translations, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    block = BLOCK.format(id="guide-pt") + encoded + "</script>"
    current = args.index.read_text(encoding="utf-8")
    captured = next(match for match in BODY.finditer(current) if match[1] == "dream-data")
    localized = next((match for match in BODY.finditer(current) if match[1] == "guide-pt"), None)
    if localized:
        current = current[:localized.start()] + block + current[localized.end():]
    else:
        current = current[:captured.end()] + "\n" + block + current[captured.end():]
    args.index.write_text(current, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
