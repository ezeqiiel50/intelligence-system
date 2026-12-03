import asyncio
import json
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pinecone import PineconeAsyncio, ServerlessSpec
from pypdf import PdfReader

from intelligence.config import get_settings
from intelligence.rag.embeddings import AsyncEmbedder

s = get_settings()


async def ensure_index(pc: PineconeAsyncio) -> None:
    existing = (await pc.list_indexes()).names()
    if s.pinecone_index_name in existing:
        desc = await pc.describe_index(s.pinecone_index_name)
        if desc.dimension != s.embedding_dim:
            raise RuntimeError(
                f"El índice '{s.pinecone_index_name}' tiene dimensión {desc.dimension}, "
                f"pero EMBEDDING_DIM={s.embedding_dim}. Borralo o usá otro nombre."
            )
        print(f"✔ El índice '{s.pinecone_index_name}' ya existe (dim={desc.dimension}).")
        return

    print(f"Creando índice serverless '{s.pinecone_index_name}'...")
    await pc.create_index(
        name=s.pinecone_index_name,
        dimension=s.embedding_dim,
        metric="cosine",
        spec=ServerlessSpec(cloud=s.pinecone_cloud, region=s.pinecone_region),
    )
    while not (await pc.describe_index(s.pinecone_index_name)).status["ready"]:
        await asyncio.sleep(2)
    print("✔ Índice listo.")


def load_file(path: Path, category: str) -> list[Document]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        parts = [(p.extract_text() or "", n) for n, p in enumerate(reader.pages, 1)]
    elif suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else [data]
        parts = [(json.dumps(i, ensure_ascii=False), n) for n, i in enumerate(items, 1)]
    else:  # .md / .txt
        parts = [(path.read_text(encoding="utf-8"), 1)]

    source = str(path.relative_to(s.docs_dir))
    return [
        Document(
            page_content=text,
            metadata={
                "source": source,
                "doc_id": path.stem,
                "category": category,
                "page": page,
            },
        )
        for text, page in parts
        if text.strip()
    ]


def load_all() -> list[Document]:
    docs: list[Document] = []
    for path in sorted(Path(s.docs_dir).rglob("*")):
        if path.suffix.lower() in {".md", ".txt", ".pdf", ".json"}:
            docs.extend(load_file(path, path.parent.name))
    if not docs:
        raise RuntimeError(f"No se encontraron documentos en {s.docs_dir}")
    return docs


async def main() -> None:
    docs = load_all()
    print(f"Documentos/páginas cargados: {len(docs)}")

    splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        encoding_name="cl100k_base",
        chunk_size=s.chunk_size_tokens,
        chunk_overlap=s.chunk_overlap_tokens,
    )
    chunks = splitter.split_documents(docs)
    for n, c in enumerate(chunks):
        c.metadata["chunk_id"] = f"{c.metadata['doc_id']}-{n}"
    print(f"Chunks generados: {len(chunks)}")

    # Corpus local para BM25
    Path(s.chunks_file).parent.mkdir(parents=True, exist_ok=True)
    with open(s.chunks_file, "w", encoding="utf-8") as f:
        for c in chunks:
            row = {"text": c.page_content, "metadata": c.metadata}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    vectors = await AsyncEmbedder().aembed_documents([c.page_content for c in chunks])

    async with PineconeAsyncio(api_key=s.pinecone_api_key) as pc:
        await ensure_index(pc)
        desc = await pc.describe_index(s.pinecone_index_name)
        async with pc.IndexAsyncio(host=desc.host) as index:
            records = [
                {
                    "id": c.metadata["chunk_id"],  # upsert idempotente
                    "values": v,
                    "metadata": {**c.metadata, "text": c.page_content},
                }
                for c, v in zip(chunks, vectors, strict=True)
            ]
            for i in range(0, len(records), 100):
                await index.upsert(
                    vectors=records[i : i + 100], namespace=s.pinecone_namespace
                )
    print(
        f"✔ {len(chunks)} chunks subidos a '{s.pinecone_index_name}' "
        f"(namespace '{s.pinecone_namespace}')."
    )


if __name__ == "__main__":
    asyncio.run(main())
