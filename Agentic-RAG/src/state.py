from langgraph.graph import StateGraph, START, END
from typing import TypedDict, List


class AgentState(TypedDict):
    question:str
    query:str
    router:str
    context:str
    chunks:List[str]
    sufficient:bool
    iterations:int
    sources:List[str]



  