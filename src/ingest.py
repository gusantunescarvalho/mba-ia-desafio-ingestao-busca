import os
import time
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_postgres import PGVector
from pathlib import Path
from langchain_google_genai import GoogleGenerativeAIEmbeddings

load_dotenv()

# Limita chamadas à API para respeitar o limite de tokens por minuto do plano gratuito.
EMBED_BATCH_SIZE = 5
EMBED_BATCH_DELAY_SECONDS = 65

def ingest_pdf():
    pass


if __name__ == "__main__":
    ingest_pdf()


# Falha antes de carregar o PDF quando alguma configuração obrigatória está ausente.
for k in ("GOOGLE_API_KEY", "DATABASE_URL","PG_VECTOR_COLLECTION_NAME","PDF_PATH","GOOGLE_EMBEDDING_MODEL"):
    if not os.getenv(k):
        raise RuntimeError(f"Environment variable {k} is not set")

PDF_PATH = os.getenv("PDF_PATH")
GOOGLE_EMBEDDING_MODEL = os.getenv("GOOGLE_EMBEDDING_MODEL")
DATABASE_URL = os.getenv("DATABASE_URL")
PG_VECTOR_COLLECTION_NAME = os.getenv("PG_VECTOR_COLLECTION_NAME")

# O PyPDFLoader lê cada página como um documento separado.
loader = PyPDFLoader(str(PDF_PATH))
docs = loader.load()

# O overlap mantém o contexto entre partes adjacentes do PDF.
sppliter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150, add_start_index=False)

chunks = sppliter.split_documents(docs)
if not chunks:
    raise SystemExit(0)

enriched = [
    Document(
        page_content = d.page_content,
        # Remove metadados vazios para evitar armazenar valores sem utilidade.
        metadata = { k: v for k, v in d.metadata.items() if v not in ("", None)}
    )
    for d in chunks
]

ids = [f"doc-{i}" for i in range(len(enriched))]

embeddings = GoogleGenerativeAIEmbeddings(
    model=GOOGLE_EMBEDDING_MODEL
)

store = PGVector(
    embeddings=embeddings,
    collection_name=PG_VECTOR_COLLECTION_NAME,
    connection=DATABASE_URL,
    use_jsonb=True
)

for start in range(0, len(enriched), EMBED_BATCH_SIZE):
    end = min(start + EMBED_BATCH_SIZE, len(enriched))
    batch = enriched[start:end]
    texts = [document.page_content for document in batch]
    embeddings_vectors = embeddings.embed_documents(
        texts,
        batch_size=EMBED_BATCH_SIZE,
    )
    # Gera os embeddings antes de inserir o lote para manter o banco sincronizado.
    store.add_embeddings(
        texts=texts,
        embeddings=embeddings_vectors,
        metadatas=[document.metadata for document in batch],
        ids=ids[start:end],
    )

    if end < len(enriched):
        # O intervalo permite que o contador de tokens por minuto seja renovado.
        time.sleep(EMBED_BATCH_DELAY_SECONDS)

print(len(chunks))
