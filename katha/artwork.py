"""Artwork prompt composition for character-consistent story illustrations."""
from .director import fingerprint

STYLES = (
    "Storybook watercolor",
    "Colored-pencil illustration",
    "Ink and wash",
    "Flat vector illustration",
    "Soft 3D animation",
    "Custom",
)


def default_artwork():
    return {"style": STYLES[0], "style_notes": "", "characters": [],
            "scene_prompts": {}}


def scene_key(scene):
    return fingerprint({key: scene.get(key, "") for key in
                        ("narration", "dialogue", "prompt")})


def compose_prompt(artwork, scene):
    parts = ["Create an original story illustration."]
    style = artwork.get("style", "").strip()
    if style and style != "Custom":
        parts.append(f"Visual style: {style}.")
    notes = artwork.get("style_notes", "").strip()
    if notes:
        parts.append(f"Style guidance: {notes}")
    characters = [
        f"{character['name'].strip()}: {character['appearance'].strip()}"
        for character in artwork.get("characters", [])
        if character.get("name", "").strip() and character.get("appearance", "").strip()
    ]
    if characters:
        parts.append("Keep these character designs consistent: " + "; ".join(characters))
    prompt = scene.get("prompt", "").strip()
    if prompt:
        parts.append(f"Scene: {prompt}")
    return "\n\n".join(parts)
