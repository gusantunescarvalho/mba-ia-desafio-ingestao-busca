# Ingestão e Busca Semântica com LangChain

Aplicação de RAG (Retrieval-Augmented Generation) que:

- lê um arquivo PDF;
- divide o conteúdo em partes menores;
- cria embeddings com a API Gemini;
- salva os embeddings no PostgreSQL com pgVector;
- responde perguntas no terminal usando somente o conteúdo encontrado no PDF.

## Tecnologias

- Python 3.12
- LangChain
- Gemini API
- PostgreSQL 17
- pgVector
- Docker e Docker Compose

## Estrutura do projeto

```text
.
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── document.pdf
├── src/
│   ├── ingest.py
│   ├── search.py
│   └── chat.py
└── README.md
```

## Pré-requisitos

Antes de começar, instale:

- Python 3.12;
- Docker com Docker Compose;
- uma chave da API Gemini;
- um arquivo PDF para ingestão.

## Instalação

Abra o terminal na pasta raiz do projeto.

### 1. Criar o ambiente virtual

Linux ou macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

### 2. Instalar as dependências

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Configuração

### 1. Criar o arquivo `.env`

Linux ou macOS:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

### 2. Preencher as variáveis

Abra o arquivo `.env` e informe os valores:

```env
GOOGLE_API_KEY=sua_chave_da_api_gemini
GOOGLE_EMBEDDING_MODEL='models/gemini-embedding-001'
GOOGLE_LLM_MODEL='gemini-3.5-flash-lite'

DATABASE_URL='postgresql+psycopg://postgres:postgres@localhost:5432/rag'
PG_VECTOR_COLLECTION_NAME='my_collection'
PDF_PATH='/caminho/absoluto/para/document.pdf'
```

Descrição das variáveis:

- `GOOGLE_API_KEY`: chave da API Gemini.
- `GOOGLE_EMBEDDING_MODEL`: modelo usado para transformar texto em embeddings.
- `GOOGLE_LLM_MODEL`: modelo usado para gerar as respostas.
- `DATABASE_URL`: URL de conexão com o PostgreSQL.
- `PG_VECTOR_COLLECTION_NAME`: nome da collection de vetores.
- `PDF_PATH`: caminho absoluto do PDF que será ingerido.

> Não envie o arquivo `.env` para o Git. Ele contém informações locais e credenciais.

## Iniciar o banco de dados

Na pasta raiz do projeto, execute:

```bash
docker compose up -d
```

Confira o status dos serviços:

```bash
docker compose ps
```

O Compose inicia o PostgreSQL e cria a extensão `vector` necessária para armazenar embeddings.

## Ingerir o PDF

Com o ambiente virtual ativo e o banco em execução:

```bash
python src/ingest.py
```

O script:

1. carrega o PDF informado em `PDF_PATH`;
2. divide o texto em partes de até 1000 caracteres, com 150 caracteres de overlap;
3. cria embeddings para cada parte;
4. salva os resultados no PostgreSQL.

A ingestão pode levar algum tempo. O projeto limita o tamanho dos lotes e aguarda entre as chamadas à API para respeitar os limites do plano gratuito da Gemini.

## Executar o chat

```bash
python src/chat.py
```

Digite uma pergunta e pressione `Enter`. O programa:

1. transforma a pergunta em embedding;
2. busca os 10 documentos mais relevantes;
3. envia o contexto e a pergunta ao modelo Gemini;
4. apresenta a resposta no terminal.

Exemplo:

```text
PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento da empresa SuperTechIABrazil é de R$ 10.000.000,00.
```

Para encerrar, digite `sair`, `exit` ou `quit`.

## Comandos úteis

Parar os containers sem remover os dados:

```bash
docker compose down
```

Ver os logs do banco:

```bash
docker compose logs -f postgres
```

Apagar os dados do banco e iniciar novamente:

```bash
docker compose down -v
docker compose up -d
```

> `docker compose down -v` remove permanentemente os dados armazenados no volume do PostgreSQL. Depois, execute `python src/ingest.py` novamente.

## Solução de problemas

### Container `postgres_rag` já existe

Remova o container conflitante:

```bash
docker rm -f postgres_rag
docker compose up -d
```

### Erro 429: limite de requisições

O plano gratuito da Gemini pode atingir o limite de tokens por minuto. Aguarde o tempo informado pela API e execute novamente a ingestão.

### Modelo não encontrado

Verifique se `GOOGLE_EMBEDDING_MODEL` e `GOOGLE_LLM_MODEL` usam modelos disponíveis para sua conta. Nomes de modelos podem mudar com o tempo.

### Erro de dimensão do vetor

Se o modelo de embeddings foi alterado após uma ingestão, apague o volume do banco e faça uma nova ingestão:

```bash
docker compose down -v
docker compose up -d
python src/ingest.py
```

### Dependências não encontradas

Confirme que o ambiente virtual está ativo e reinstale os pacotes:

```bash
source venv/bin/activate
python -m pip install -r requirements.txt
```
