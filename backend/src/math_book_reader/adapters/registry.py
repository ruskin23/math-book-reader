from math_book_reader.db import Database
from math_book_reader.domain import ExperimentConfig
from math_book_reader.ports import Chunker, Embedder, Retriever, VectorStore

lazy from .chunkers.one_per_extraction import OnePerExtractionChunker
lazy from .embedders.sentence_transformer import SentenceTransformerEmbedder
lazy from .retrievers.dense import DenseRetriever
lazy from .stores.pgvector import PgvectorStore


def build_embedder(type: str, options: dict) -> Embedder:
    if type == "sentence_transformer":
        return SentenceTransformerEmbedder(**options)
    raise ValueError(f"unknown embedder type: {type!r}")


def build_chunker(type: str, options: dict) -> Chunker:
    if type == "one_per_extraction":
        return OnePerExtractionChunker(**options)
    raise ValueError(f"unknown chunker type: {type!r}")


def build_store(type: str, options: dict, *, experiment: str, db: Database) -> VectorStore:
    if type == "pgvector":
        return PgvectorStore(experiment=experiment, db=db, **options)
    raise ValueError(f"unknown vector store type: {type!r}")


def build_retriever(type: str, options: dict, *, embedder: Embedder, store: VectorStore) -> Retriever:
    if type == "dense":
        return DenseRetriever(embedder=embedder, store=store, **options)
    raise ValueError(f"unknown retriever type: {type!r}")


def build_experiment(exp: ExperimentConfig, db: Database) -> tuple[Embedder, Chunker, VectorStore, Retriever]:
    embedder = build_embedder(exp.embedder.type, exp.embedder.options)
    chunker = build_chunker(exp.chunker.type, exp.chunker.options)
    store = build_store(exp.store.type, exp.store.options, experiment=exp.name, db=db)
    retriever = build_retriever(exp.retriever.type, exp.retriever.options, embedder=embedder, store=store)
    return embedder, chunker, store, retriever
