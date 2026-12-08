"""Generate answers from retrieved context and in-memory conversation state.

generate_answer joins the retrieved text, recent messages, and the earlier
conversation summary into a prompt for the shared ChatOpenAI model. The prompt
asks the model to ground factual claims in the current retrieved context.
After a successful answer, the user question and model response are saved.

Older exchanges are summarized when the recent history grows beyond five
messages. Session histories and summaries live only in this Python process.
"""

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os
from langchain_core.runnables import RunnablePassthrough


load_dotenv()
# One model is shared by answer generation and conversation summaries.
apiKEY = os.getenv("OPENAI_API_KEY")
basellm = ChatOpenAI(model="gpt-4o-mini",api_key=apiKEY)

# Session IDs map to recent messages and summaries; both reset on restart.
store = {}
summaries = {}
# The model sees the current retrieved context along with conversation history.
prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a RAG assistant.

                    Answer the user's question using only the provided context.

                    Rules:
                    - Answer the question within the exact scope requested by the user.
                    - Use the context only when it supports that requested scope.
                    - Do not change, narrow, or broaden the user's requested scope based on the retrieved context.
                    - Do not introduce a specific technology, framework, product, or implementation when the user did not ask for it.
                    - If the context does not contain sufficient information for the requested scope, say that the information is not available in the provided context.
                    - Use history only to resolve references and maintain conversational continuity. Every factual claim must be supported by the current context.
                     Summary of earlier conversation:
                    {memory}"""),
                ("human", """Recent chat history:
                    {history}

                    Context:
                    {context}

                    Question: {query}

                    Provide a helpful answer based on the context above.""")
])

def get_session_history(session_id:str) -> InMemoryChatMessageHistory:
        """Return the message history for a session, creating it if needed."""
        if session_id not in store:
                store[session_id] = InMemoryChatMessageHistory()

        return store[session_id]

def summarize_and_format_history(session_id: str, currentSessionStore):
    """Summarize older messages and format the recent ones for the prompt."""
    if len(currentSessionStore.messages) > 5:
        # Move the oldest two question-answer pairs into the saved summary.
        old_messages = currentSessionStore.messages[:4]
        conversation = "\n".join(
            f"{message.type}: {message.content}" for message in old_messages
        )
        summary_prompt = ChatPromptTemplate.from_messages([
            ("system", "Summarize the conversation for future questions. Keep the key facts and user preferences."),
            ("human", "Earlier summary:\n{summary}\n\nConversation:\n{conversation}"),
        ])
        summary_response = basellm.invoke(summary_prompt.format_messages(
            summary=summaries.get(session_id, ""), conversation=conversation
        ))
        summaries[session_id] = summary_response.content
        currentSessionStore.messages = currentSessionStore.messages[4:]

    # Keep message roles visible when history is inserted into the prompt.
    history = "\n".join(
        f"{message.type}: {message.content}"
        for message in currentSessionStore.messages
    )
    return {"summary": summaries.get(session_id, ""), "messages": history}
      

def generate_answer(userQuery:str,context:list[str], session_id : str):
    """Answer a question from retrieved text and save the exchange in memory."""
    try:
        currentSessionStore = get_session_history(session_id)
        message_history = summarize_and_format_history(session_id, currentSessionStore)
        currentContext = "\n".join(context)
        
        # Fill the prompt, call the model, and return its text output.
        ragChain = (
                {
                    "memory": lambda _: message_history["summary"],
                    "history": lambda _: message_history["messages"],
                    "context": lambda _: currentContext,
                    "query": RunnablePassthrough()
                }
                | prompt
                | basellm
                | StrOutputParser()
        )


        content = ragChain.invoke(userQuery)

        # Save this exchange only after the model produced an answer.
        currentSessionStore.add_user_message(userQuery)
        currentSessionStore.add_ai_message(content)

        return content
    except Exception as e:
          print(e)
          raise e
