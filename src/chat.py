from search import search_prompt


def main():
    # Cria a cadeia RAG uma única vez antes de iniciar o loop do terminal.
    chain = search_prompt()

    print("Chat iniciado. Digite 'sair' para encerrar.")

    while True:
        try:
            question = input("PERGUNTA: ").strip()
        except (EOFError, KeyboardInterrupt):
            # Permite encerrar com Ctrl+C ou quando a entrada termina.
            print("\nChat encerrado.")
            break

        if question.lower() in {"sair", "exit", "quit"}:
            print("Chat encerrado.")
            break

        if not question:
            # Não envia perguntas vazias para a cadeia RAG.
            continue

        # invoke executa todo o fluxo: busca, montagem do prompt e chamada à LLM.
        answer = chain.invoke(question)
        print(f"RESPOSTA: {answer}")


if __name__ == "__main__":
    main()