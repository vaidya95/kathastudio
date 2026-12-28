import json
from dataclasses import dataclass, field
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

LANGUAGES = ["Marathi", "Hindi", "English"]


@dataclass
class Page:
    filename: str
    digest: str
    thumbnail: bytes
    data: bytes | None = None


@dataclass
class Project:
    name: str
    language: str = "Marathi"
    story: str = ""
    pages: list[Page] = field(default_factory=list)
    id: int | None = None
    youtube: dict = field(default_factory=dict)
    director: dict = field(default_factory=dict)
    artwork: dict = field(default_factory=dict)


def read_page(path):
    path = Path(path)
    if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        raise ValueError(f"Choose a JPG, JPEG or PNG file ({path.name}).")
    data = path.read_bytes()
    try:
        with Image.open(BytesIO(data), formats=["JPEG", "PNG"]) as image:
            image.thumbnail((960, 960))
            preview = ImageOps.exif_transpose(image).convert("RGB")
            buffer = BytesIO()
            preview.save(buffer, "JPEG", quality=90)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError(f"Cannot decode {path.name}. Check the image and retry.") from error
    return Page(path.name, sha256(data).hexdigest(), buffer.getvalue(), data)


class Library:
    def __init__(self, database):
        self.database = database

    def history(self):
        with self.database.connect() as db:
            return db.execute("""
                SELECT id,name,language,datetime(updated,'localtime')
                FROM projects ORDER BY updated DESC,id DESC
            """).fetchall()

    def load(self, key):
        with self.database.connect() as db:
            row = db.execute("SELECT name,language,story FROM projects WHERE id=?", (key,)).fetchone()
            if not row:
                raise ValueError("Project no longer exists.")
            pages = [Page(*item) for item in db.execute("""
                SELECT filename,hash,thumb FROM pages JOIN images USING(hash)
                WHERE project=? ORDER BY position
            """, (key,))]
            plan = db.execute("SELECT draft FROM youtube_plans WHERE project=?", (key,)).fetchone()
            director = db.execute("SELECT draft FROM story_plans WHERE project=?", (key,)).fetchone()
            artwork = db.execute("SELECT draft FROM artwork_plans WHERE project=?", (key,)).fetchone()
            return Project(*row, pages, key, json.loads(plan[0]) if plan else {},
                           json.loads(director[0]) if director else {},
                           json.loads(artwork[0]) if artwork else {})

    def save(self, project):
        fields = project.name.strip(), project.language, project.story
        if not fields[0] or project.language not in LANGUAGES:
            raise ValueError("Enter a project name and choose a language.")
        key = project.id
        with self.database.connect() as db:
            if key is None:
                key = db.execute("INSERT INTO projects(name,language,story) VALUES(?,?,?)",
                                 fields).lastrowid
            else:
                db.execute("""UPDATE projects SET name=?,language=?,story=?,
                           updated=CURRENT_TIMESTAMP WHERE id=?""", (*fields, key))
                db.execute("DELETE FROM pages WHERE project=?", (key,))
            db.execute("INSERT OR REPLACE INTO youtube_plans VALUES(?,?)",
                       (key, json.dumps(project.youtube, ensure_ascii=False)))
            db.execute("INSERT OR REPLACE INTO story_plans VALUES(?,?)",
                       (key, json.dumps(project.director, ensure_ascii=False)))
            db.execute("INSERT OR REPLACE INTO artwork_plans VALUES(?,?)",
                       (key, json.dumps(project.artwork, ensure_ascii=False)))
            for index, page in enumerate(project.pages):
                if page.data is not None:
                    db.execute("INSERT OR IGNORE INTO images VALUES(?,?,?)",
                               (page.digest, page.data, page.thumbnail))
                db.execute("INSERT INTO pages VALUES(?,?,?,?)",
                           (key, index, page.filename, page.digest))
            db.execute("DELETE FROM images WHERE hash NOT IN (SELECT hash FROM pages)")
        project.id = key
        for page in project.pages:
            page.data = None
