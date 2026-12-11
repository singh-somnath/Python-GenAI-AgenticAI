from langgraph.graph import StateGraph,START, END
from state import AgentState


def router_node(state:AgentState) -> AgentState:
    return state

def reterival_node(state:AgentState)-> AgentState:    
    return state

def reformulate_node(state:AgentState) -> AgentState:
    return state

def synthesis_node(state:AgentState)->AgentState:
    return state

def grounding_node(state:AgentState)->AgentState:
    return state

def should_reformulate(state:AgentState):
    if not state['sufficient'] and state['iterations'] <=2:
        return "retry"
    else:
        return "continue"

