from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
import os
from langchain_core.messages import HumanMessage, SystemMessage

OPENAI_MODEL = "gpt-4o-mini"

def getLLM(temprature:float = 0.0):
    load_dotenv()
    apiKEY= os.getenv("OPENAI_API_KEY")
    return ChatOpenAI(model=OPENAI_MODEL,api_key=apiKEY,temperature=temprature)

def complete(query:str,systemPrompt:str="",context:str=""):

    messages =[]
    llm = getLLM()
    if SystemMessage:
       sysMsg = SystemMessage(content=systemPrompt) 
       messages.append(sysMsg)

    if context:
        humanQuery = f"Context : {context} Query : {query}"
    else:
        humanQuery = f"Query : {query}"

    messages.append(HumanMessage(content=humanQuery))
    return llm.invoke(messages).content.strip()




    

