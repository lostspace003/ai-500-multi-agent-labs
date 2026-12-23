"""Index schema, upload, and the four ways to query: keyword, vector, hybrid, hybrid + semantic ranker."""
import re
import time

from azure.search.documents.indexes.models import (HnswAlgorithmConfiguration, SearchField, SearchFieldDataType,
                                                   SearchIndex, SearchableField, SemanticConfiguration, SemanticField,
                                                   SemanticPrioritizedFields, SemanticSearch, SimpleField, SynonymMap,
                                                   VectorSearch, VectorSearchProfile)
from azure.search.documents.models import VectorizedQuery

from .clients import DIMS, client, embed, index_client, respond

SYNONYMS = SynonymMap(name="insurance", synonyms=[
    "BI, business interruption",
    "ICOW, increased cost of working", "MD, material damage"])
VECTORS = VectorSearch(algorithms=[HnswAlgorithmConfiguration(name="hnsw-config")],
                       profiles=[VectorSearchProfile(name="hnsw", algorithm_configuration_name="hnsw-config")])
SEMANTIC = SemanticSearch(configurations=[SemanticConfiguration(name="clauses", prioritized_fields=SemanticPrioritizedFields(
    title_field=SemanticField(field_name="title"), content_fields=[SemanticField(field_name="content")]))])
FIELDS = ["key", "source", "doc", "clauses", "title", "content"]


def schema(name, dims=DIMS):
    text = SearchFieldDataType.String
    return SearchIndex(name=name, fields=[
        SimpleField(name="key", type=text, key=True),
        SimpleField(name="source", type=text, filterable=True),
        SimpleField(name="doc", type=text, filterable=True),
        SimpleField(name="clauses", type=SearchFieldDataType.Collection(text), filterable=True),
        SearchableField(name="title"),
        SearchableField(name="content", analyzer_name="en.microsoft", synonym_map_names=["insurance"]),
        SearchField(name="content_vector", searchable=True, type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                    vector_search_dimensions=dims, vector_search_profile_name="hnsw")],
        vector_search=VECTORS, semantic_search=SEMANTIC)


def key(chunk_id):
    return re.sub(r"[^A-Za-z0-9_\-=]", "_", chunk_id)          # keys allow letters, digits, _ - =


def build(name, chunks):
    indexes = index_client()
    indexes.create_or_update_synonym_map(SYNONYMS)
    if name in set(indexes.list_index_names()):
        indexes.delete_index(name)
    indexes.create_index(schema(name))
    vectors = embed([f"{c['title']}\n{c['content']}" for c in chunks])
    docs = [{"key": key(c["id"]), "source": c["source"], "doc": c["doc"], "clauses": c["clauses"], "title": c["title"],
             "content": c["content"], "content_vector": v} for c, v in zip(chunks, vectors)]
    for i in range(0, len(docs), 100):
        client(name).upload_documents(docs[i:i + 100])
    time.sleep(3)                                                # let the index catch up before the first query
    print(f"{name}: {len(docs)} chunks")


def rows(results):
    out = []
    for r in results:
        captions = r.get("@search.captions") or []
        out.append({"key": r["key"], "source": r["source"], "doc": r["doc"], "clauses": r["clauses"], "title": r["title"],
                    "score": r["@search.score"], "reranker": r.get("@search.reranker_score"),
                    "caption": captions[0].text if captions else r["content"][:140].replace("\n", " ")})
    return out


def keyword(index, query, top=5):
    return rows(client(index).search(search_text=query, top=top, select=FIELDS))


def vector(index, query, top=5):
    v = VectorizedQuery(vector=embed(query), k_nearest_neighbors=top, fields="content_vector")
    return rows(client(index).search(search_text=None, vector_queries=[v], top=top, select=FIELDS))


def hybrid(index, query, weight=1.0, top=5):
    v = VectorizedQuery(vector=embed(query), weight=weight, k_nearest_neighbors=50, fields="content_vector")
    return rows(client(index).search(search_text=query, vector_queries=[v], top=top, select=FIELDS))


IDENTIFIER = re.compile(r"\b([A-Z]{2,}-\d+|\d+\.\d+|CLM-\d+)\b")
FOLLOW_UP = re.compile(r"^(and|what about|same|it|that)\b", re.I)


def needs_rewrite(query):
    if IDENTIFIER.search(query):
        return False                                             # never touch a code
    return len(query.split()) < 4 or bool(FOLLOW_UP.search(query))


def rewrite(query, context):
    prompt = ("Rewrite the follow-up as one standalone search query."
              " Keep every number and code. Return only the query.")
    return respond(prompt, f"Context: {context}\nFollow-up: {query}").strip()


def reranked(index, query, context="", weight=1.0, top=5):
    """Hybrid retrieves fifty; the semantic ranker reorders; returns (query used, top rows with reranker scores)."""
    if context and needs_rewrite(query):
        query = rewrite(query, context)
    v = VectorizedQuery(vector=embed(query), weight=weight, k_nearest_neighbors=50, fields="content_vector")
    results = client(index).search(search_text=query, vector_queries=[v], top=top, select=FIELDS,
                                   query_type="semantic", semantic_configuration_name="clauses",
                                   query_caption="extractive")
    return query, rows(results)
