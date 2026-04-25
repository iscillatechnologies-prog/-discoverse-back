"""Artifact generators: PDF, CSV, charts. Stored on disk under DATA_DIR."""
from __future__ import annotations
import io
import os
from datetime import datetime
from uuid import uuid4
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

DATA_DIR = os.environ.get("DATA_DIR", "./data/artifacts")
os.makedirs(DATA_DIR, exist_ok=True)


def _path(ext: str) -> tuple[str, str]:
    name = f"{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:8]}.{ext}"
    return name, os.path.join(DATA_DIR, name)


async def generate_pdf_report(*, title: str, body_md: str, user_id: str, conversation_id: str) -> dict:
    name, path = _path("pdf")
    doc = SimpleDocTemplate(path, pagesize=LETTER)
    styles = getSampleStyleSheet()
    story = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
    for line in body_md.splitlines():
        if not line.strip():
            story.append(Spacer(1, 8))
            continue
        if line.startswith("# "):
            story.append(Paragraph(line[2:], styles["Heading1"]))
        elif line.startswith("## "):
            story.append(Paragraph(line[3:], styles["Heading2"]))
        elif line.startswith("### "):
            story.append(Paragraph(line[4:], styles["Heading3"]))
        else:
            story.append(Paragraph(line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), styles["BodyText"]))
    doc.build(story)
    return {
        "name": name, "path": path, "mime_type": "application/pdf",
        "size": os.path.getsize(path), "user_id": user_id, "conversation_id": conversation_id,
    }


async def generate_csv(csv_text: str, user_id: str, conversation_id: str) -> dict:
    name, path = _path("csv")
    with open(path, "w") as f:
        f.write(csv_text)
    return {
        "name": name, "path": path, "mime_type": "text/csv",
        "size": os.path.getsize(path), "user_id": user_id, "conversation_id": conversation_id,
    }


async def generate_chart(csv_text: str, user_id: str, conversation_id: str) -> dict:
    df = pd.read_csv(io.StringIO(csv_text))
    name, path = _path("png")
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=120)
    if df.shape[1] >= 2:
        df.plot(x=df.columns[0], y=df.columns[1:], ax=ax)
    else:
        df.plot(ax=ax)
    ax.set_title("Generated chart")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return {
        "name": name, "path": path, "mime_type": "image/png",
        "size": os.path.getsize(path), "user_id": user_id, "conversation_id": conversation_id,
    }
