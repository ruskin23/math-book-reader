import numpy as np
lazy from sentence_transformers import SentenceTransformer


class SentenceTransformerEmbedder:
    def __init__(
        self,
        model: str = "BAAI/bge-small-en-v1.5",
        *,
        query_prefix: str = "",
        document_prefix: str = "",
        normalize: bool = True,
        batch_size: int = 32,
    ) -> None:
        self._model = SentenceTransformer(model)
        self._query_prefix = query_prefix
        self._document_prefix = document_prefix
        self._normalize = normalize
        self._batch_size = batch_size
        self.dim = int(self._model.get_embedding_dimension())
        self.name = f"sentence_transformer:{model}"

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        prepared = [self._document_prefix + t for t in texts]
        vectors = self._model.encode(
            prepared,
            batch_size=self._batch_size,
            normalize_embeddings=self._normalize,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32)

    def embed_query(self, text: str) -> np.ndarray:
        vector = self._model.encode(
            [self._query_prefix + text],
            normalize_embeddings=self._normalize,
            convert_to_numpy=True,
            show_progress_bar=False,
        )[0]
        return np.asarray(vector, dtype=np.float32)
