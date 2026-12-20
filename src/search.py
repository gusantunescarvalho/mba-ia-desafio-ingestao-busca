import os
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_postgres import PGVector
from langchain_google_genai import (
    ChatGoogleGenerativeAI,
    GoogleGenerativeAIEmbeddings,
)

load_dotenv()


PROMPT_TEMPLATE = """
CONTEXTO:
{contexto}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta}

RESPONDA A "PERGUNTA DO USUÁRIO"
"""


def format_docs(docs):
    # Numera os documentos para deixar a origem de cada trecho visível no prompt.
    return "\n\n".join(
        f"Documento {i}:\n{doc.page_content}"
        for i, doc in enumerate(docs, start=1)
    )


def search_prompt():
    # Valida a configuração antes de criar o cliente e acessar o banco.
    required_variables = (
        "GOOGLE_API_KEY",
        "DATABASE_URL",
        "PG_VECTOR_COLLECTION_NAME",
        "GOOGLE_EMBEDDING_MODEL",
    )
    missing = [name for name in required_variables if not os.getenv(name)]
    if missing:
        raise RuntimeError(
            "Variáveis de ambiente ausentes: " + ", ".join(missing)
        )

    embeddings = GoogleGenerativeAIEmbeddings(
        model=os.environ["GOOGLE_EMBEDDING_MODEL"]
    )
    # O mesmo modelo usado na ingestão deve vetorizar as perguntas.
    store = PGVector(
        embeddings=embeddings,
        collection_name=os.environ["PG_VECTOR_COLLECTION_NAME"],
        connection=os.environ["DATABASE_URL"],
        use_jsonb=True,
    )
    retriever = store.as_retriever(
        search_type="similarity",
        # Recupera dez trechos para fornecer contexto suficiente à LLM.
        search_kwargs={"k": 10},
    )
    prompt = ChatPromptTemplate.from_messages(
        [("human", PROMPT_TEMPLATE)]
    )
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GOOGLE_LLM_MODEL", "gemini-3.5-flash-lite"),
    )

    # A cadeia recupera contexto, monta o prompt, chama a LLM e retorna texto puro.
    return (
        {
            "contexto": retriever | format_docs,
            "pergunta": RunnablePassthrough(),
        }
        | prompt
        | llm
        | StrOutputParser()
    )