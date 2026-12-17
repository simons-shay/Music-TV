import base64
import random

from openai import OpenAI

from ..config import ROOT

FACES_DIR = ROOT / "real_faces"

CLASSIFIER_PROMPT = """You are an image analysis system.
Classify if this album cover is suitable for AI face-swapping and band member replacement.

CRITERIA FOR 'EDIT':
- Must feature ONE OR MORE CLEAR, REALISTIC PHOTOGRAPHIC HUMAN FACES/BAND MEMBERS.
- The faces must be clearly visible and prominent.

CRITERIA FOR 'SKIP':
- Best of, Greatest Hits, Anthology, or Compilation album covers.
- No human faces present (landscapes, objects, abstract art, text/logos).
- Cartoon, vector, anime, drawn, heavily stylized, shadow/silhouette, or low-quality faces.
- Crowd scenes where faces are tiny or distant.

If suitable for edit, reply with ONLY 'EDIT_X' where X is the number of clear faces (e.g., EDIT_1, EDIT_2).
Otherwise, reply with ONLY 'SKIP'."""

DIRECTOR_PROMPT = """You are an expert technical art director. Your task is to write a highly precise prompt for an inpainting AI model. You are adapting a square album cover while specifically mapping provided portrait references onto the original subjects.

### CORE OBJECTIVES ###
1. FACIAL ADAPTATION: Morph the facial features of the existing band members to match the provided references, retaining original expressions, hairstyles, art style, and lighting.

### PORTRAIT MAPPING GUIDE ###
Image 0 is the base album cover. Map the reference faces onto the band members using this strict index:
{guide}
"""


class OpenAIFaceSwap:
    def __init__(self, settings):
        self.client = OpenAI()
        self.people = settings.people
        self.vision_model = settings.vision_model
        self.image_model = settings.image_model

    def swap(self, cover_path, track):
        photos = {p: sorted(FACES_DIR.glob(f"{p}*.jpg")) for p in self.people}
        available = [p for p in self.people if photos[p]]
        if not available:
            print("[AI] No photos in real_faces/ match the people in settings.toml.")
            return None

        faces = self._count_faces(cover_path)
        if not faces:
            return None
        chosen = random.sample(available, min(faces, len(available)))
        print(f"[AI] Swapping in {', '.join(chosen)}...")

        images, guide = [cover_path], []
        for person in chosen:
            first = len(images)
            images += photos[person]
            labels = ", ".join(f"Image {i}" for i in range(first, len(images)))
            guide.append(f"- {person} is strictly defined ONLY by: {labels}")

        result = self.client.images.edit(
            model=self.image_model,
            image=images,
            prompt=self._write_prompt(track, faces, "\n".join(guide)),
            size="1024x1024",
        )
        return base64.b64decode(result.data[0].b64_json)

    def _count_faces(self, cover_path):
        cover = base64.b64encode(cover_path.read_bytes()).decode()
        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=[
                {"role": "system", "content": CLASSIFIER_PROMPT},
                {"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{cover}"}},
                ]},
            ],
            max_tokens=10,
        )
        decision = response.choices[0].message.content.strip().upper()
        print(f"[AI] Cover check: {decision}")
        if not decision.startswith("EDIT"):
            return 0
        count = decision.split("_")[-1]
        return int(count) if count.isdigit() else len(self.people)

    def _write_prompt(self, track, faces, guide):
        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=[
                {"role": "system", "content": DIRECTOR_PROMPT.format(guide=guide)},
                {"role": "user", "content": (
                    f"Album cover: '{track.album}' by '{track.artist}'. Adapt the facial features "
                    f"of the {faces} subjects using the provided portrait references."
                )},
            ],
            max_tokens=600,
        )
        return response.choices[0].message.content
