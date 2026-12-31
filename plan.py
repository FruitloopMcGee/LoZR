import base64

import planworld

# A plan that can be given to someone who should not read it. Scrambled, not safe: this and www/js/plan.js show how
SECRET = "LoZR secret plan"


def readSecret(text):
    """A plan file's text, if it is secret or not"""
    if not text.startswith(SECRET):
        return text
    data = base64.b64decode("".join(text.splitlines()[1:]))
    key, result = 0x5A, bytearray()
    for byte in data:
        result.append(byte ^ key)
        key = key * 5 + byte + 0x3B & 0xFF
    return result.decode("utf-8")


# Helper class to read and store planomizer data
class Plan:
    def __init__(self, filename):
        self.forced_items = {}
        self.item_pool = {}
        self.world = planworld.Choices()  # bosses, entrances, doors...
        self.seed = None  # the world the plan is for (plandoMaker.py): which places there are can depend on the seed
        item_group = {}
        if filename is None:
            return

        with open(filename, "rt", encoding="utf-8") as f:
            text = readSecret(f.read())
        for line in text.splitlines():
            line = line.strip()
            if line.upper().startswith("HINT:"):  # (the player's own text: everything after the second colon)
                _, name, text = (line + "::").split(":", 2)
                self.world.hints[name.strip().upper()] = text[:-2].strip()
                continue
            if line.upper().startswith("DRAWING:"):  # (its last part is the player's own texts: roomdraw.py)
                _, name, code = (line + "::").split(":", 2)
                *code, texts = (code[:-2].strip() + "/" * max(0, 7 - code.count("/"))).split("/", 7)
                texts, _, screens = texts.partition("/")
                self.world.drawings[name.strip().upper()] = "/".join([part.upper() for part in code] + [texts, screens.upper()]).rstrip("/")
                continue
            if ";" in line:
                line = line[:line.find(";")]
            if "#" in line:
                line = line[:line.find("#")]
            if ":" not in line:
                continue
            entry_type, params = map(str.strip, line.upper().split(":", 1))
            if entry_type == "SEED":
                self.seed = params or None
                self.world.seed = params
                continue
            if self.world.readLine(entry_type, params):
                continue

            if entry_type == "LOCATION" and ":" in params:
                location, item = map(str.strip, params.split(":", 1))
                if item == "":
                    continue
                if item.startswith("[") and item.endswith("]"):
                    item = item_group[item[1:-1]]
                if "," in item:
                    item = list(map(str.strip, item.split(",")))
                self.forced_items[location] = item
            elif entry_type == "POOL" and ":" in params:
                item, count = map(str.strip, params.split(":", 1))
                self.item_pool[item] = self.item_pool.get(item, 0) + int(count)
            elif entry_type == "GROUP" and ":" in params:
                name, item = map(str.strip, params.split(":", 1))
                if item == "":
                    continue
                if "," in item:
                    item = list(map(str.strip, item.split(",")))
                item_group[name] = item
