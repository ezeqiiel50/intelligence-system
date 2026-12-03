from intelligence.rag.retriever import rrf_fuse
from intelligence.schemas import DocumentMetadata, RetrievedChunk


def _chunk(cid: str) -> RetrievedChunk:
    return RetrievedChunk(
        id=cid, text=cid, score=0.0, metadata=DocumentMetadata(source="x.md", chunk_id=cid)
    )


def test_rrf_prioriza_chunks_presentes_en_ambas_listas():
    sparse = [_chunk("a"), _chunk("b")]
    dense = [_chunk("b"), _chunk("c")]
    fused = rrf_fuse([(sparse, 0.5), (dense, 0.5)], k=3)
    assert fused[0].id == "b"
    assert {c.id for c in fused} == {"a", "b", "c"}


def test_rrf_respeta_k():
    lista = [_chunk(str(i)) for i in range(10)]
    assert len(rrf_fuse([(lista, 1.0)], k=4)) == 4