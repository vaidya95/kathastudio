"""Story planning values and a deterministic extractive baseline."""
from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from math import ceil
import re

OVERVIEW = ("title", "summary", "characters", "locations")
FIELDS = ("narration", "dialogue", "prompt")


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


@dataclass(frozen=True)
class Brief:
    story: str
    language: str
    seconds: int
    rate: int
    format: str

    @property
    def budget(self):
        return self.seconds * self.rate // 60

    @property
    def key(self):
        return fingerprint(asdict(self))


def timing(scene, rate):
    words = sum(len(scene[k].split()) for k in FIELDS[:2])
    return words, ceil(words * 60 / rate)


def validate(plan):
    if not isinstance(plan, dict) or not isinstance(plan.get("scenes"), list):
        raise ValueError("Expected a JSON object with scenes.")
    if not 1 <= len(plan["scenes"]) <= 100:
        raise ValueError("Provide between 1 and 100 scenes.")
    def fields(item, keys):
        if not isinstance(item, dict) or any(not isinstance(item.get(k), str) for k in keys):
            raise ValueError("Missing or invalid text fields in the plan.")
        return {k: item[k].strip() for k in keys}
    result = fields(plan, OVERVIEW)
    result["scenes"] = [fields(s, FIELDS) for s in plan["scenes"]]
    if not result["title"] or not result["summary"]:
        raise ValueError("Add a title and summary.")
    for i, scene in enumerate(result["scenes"], 1):
        if not scene["prompt"] or not (scene["narration"] or scene["dialogue"]):
            raise ValueError(f"Scene {i} needs spoken text and a visual prompt.")
    return result


PEOPLE = set(("fox rabbit lion king queen girl boy mother father bear crow mouse turtle bird "
              "ससा कोल्हा सिंह राजा राणी रानी मुलगा मुलगी आई बाबा कासव कावळा "
              "खरगोश लोमड़ी शेर लड़की लड़का माँ कौआ कछुआ").split())
PLACES = set(("forest river village school house lake palace garden jungle mountain city "
              "जंगल नदी गाव गावात जंगलात शाळा घर बाग राजवाडा डोंगर गाँव स्कूल तालाब महल शहर").split())


class Extractive:
    label = "Offline • sentence extraction"

    def generate(self, brief):
        lines = [s.strip() for s in re.split(r'(?<=[.!?।])\s+|(?<=[.!?।]["”])\s+|\n+', brief.story) if s.strip()]
        if not lines:
            raise ValueError("Enter a story first.")
        tokens = re.findall(r"[^\W\d_]+(?:[\u0900-\u0963]+)?", brief.story)
        people = [t for t in tokens if t.lower() in PEOPLE]
        people.extend(re.findall(r'([A-Z][a-z]+|[\u0900-\u0963]+)\s+(?:said|asked|म्हणाला|म्हणाली|बोला|बोली|ने)\b', brief.story))
        places = [t for t in tokens if t.lower() in PLACES]
        # Prefer recurring terms and preserve the opening and resolution when possible.
        counts = Counter(w.casefold() for w in tokens if len(w) > 2)
        def score(i):
            words = lines[i].casefold().split()
            return sum(counts[w.strip(".,!?।")] for w in words) / max(1, len(words)) ** .5
        priority = list(dict.fromkeys([0, len(lines)-1] +
                        sorted(range(len(lines)), key=score, reverse=True)))
        summary = " ".join(lines[i] for i in sorted(priority[:3]))
        selected = []
        remaining = brief.budget
        for i in priority:
            size = len(lines[i].split())
            if size <= remaining:
                selected.append(i)
                remaining -= size
        chosen = [lines[i] for i in sorted(selected)] or [lines[0]]
        groups = chosen[:1]
        goal = max(10, brief.rate // 6, ceil(sum(len(s.split()) for s in chosen) / 45))
        for line in chosen[1:]:
            if (len(groups) == 1 or len(groups[-1].split()) >= goal or
                    (len(chosen) <= 40 and any(mark in groups[-1] for mark in '”"'))):
                groups.append(line)
            else:
                groups[-1] += " " + line
        scenes = []
        for group in groups:
            quotes = re.findall(r'["“]([^"”]+)["”]', group)
            narration = re.sub(r'["“][^"”]+["”]', '', group).strip() if quotes else group
            scenes.append(dict(narration=narration, dialogue=" ".join(quotes),
                               prompt=f"Original cartoon, {brief.format}. Illustrate this moment: {group}"))
        return validate(dict(title=" ".join(lines[0].split()[:8]), summary=summary,
                             characters=", ".join(dict.fromkeys(people)),
                             locations=", ".join(dict.fromkeys(places)), scenes=scenes))
