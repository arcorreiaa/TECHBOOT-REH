"""Reindexação da base REH (TF-IDF em memória ao iniciar o retriever)."""

from pathlib import Path

from rag.knowledge import build_rag_documents, load_corredores


def main() -> None:
    data_dir = Path(__file__).resolve().parent.parent / "data" / "reh"
    corridors = load_corredores()
    docs = build_rag_documents()
    print(f"Data dir: {data_dir}")
    print(f"Corredores: {len(corridors)}")
    print(f"Chunks RAG: {len(docs)}")
    for d in docs[:6]:
        print(f"  - {d['id']} ({d['tma']})")


if __name__ == "__main__":
    main()