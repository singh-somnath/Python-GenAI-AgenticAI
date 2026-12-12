"""Provide the terminal chat interface for the shared RAG service."""

from backend.rag_service import RagService


def main():
    """Start terminal chat and handle questions until the user exits."""
    try:
        # Load the same search and answer pipeline used by the browser API.
        service = RagService()
        while True:
            question = input("Enter your query [exit/reset] : ").strip()
            if question.lower() == "exit":
                break
            if question.lower() == "reset":
                # Reset clears this terminal session's follow-up context.
                service.reset()
                print("Conversation cleared.")
                continue
            if not question:
                continue
            # Show the answer and the document locations associated with its citations.
            turn = service.ask(question)
            print(turn["answer"])
            for source in turn["sources"]:
                page = f', page {source["page_number"]}' if source["page_number"] else ""
                print(f'Source: {source["file_name"]}{page}')

    except Exception:
        print("The application could not complete the request. Check the local setup.")


if __name__ == "__main__":
    main()
