from pathlib import Path
import chromadb
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()
ROOT = Path(__file__).resolve().parent.parent
KB_DIR = ROOT / "knowledge"
DB_DIR = ROOT / "data" / "chroma"  # inside data/, so it's git-ignored
EMBED_MODEL = "text-embedding-3-small"


def embed(texts: list[str]) -> list[list[float]]:
    resp = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [d.embedding for d in resp.data]


def get_collection():
    db = chromadb.PersistentClient(path=str(DB_DIR))
    return db.get_or_create_collection("knowledge")


def chunk_file(path: Path) -> list[str]:
    """Split a markdown file into one chunk per '## ' section."""
    parts = path.read_text(encoding="utf-8").split("\n## ")
    return [("## " + p if i else p).strip() for i, p in enumerate(parts) if p.strip()]


def build_index() -> int:
    """Read all knowledge files and store their chunks in Chroma."""
    ids, docs, metas = [], [], []
    for f in KB_DIR.glob("*.md"):
        for i, chunk in enumerate(chunk_file(f)):
            ids.append(f"{f.stem}-{i}")
            docs.append(chunk)
            metas.append({"source": f.name})
    col = get_collection()
    col.upsert(ids=ids, documents=docs, metadatas=metas, embeddings=embed(docs))
    return len(ids)


def search_knowledge(query: str, k: int = 3) -> list[dict]:
    """Return the k chunks whose meaning is closest to the query."""
    res = get_collection().query(query_embeddings=embed([query]), n_results=k)
    return [{"source": m["source"], "text": d}
            for d, m in zip(res["documents"][0], res["metadatas"][0])]