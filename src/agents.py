from typing import Literal, Union
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.types import Command
from src.state import AgentState
from src.llm import get_model
from pydantic import BaseModel, Field

# Structured output for QA
class QAResult(BaseModel):
    passes: bool = Field(description="Whether the code meets the specification requirements")
    feedback: str = Field(description="Detailed feedback or list of issues found during review")

def pm_agent(state: AgentState) -> Command[Literal["developer"]]:
    """Product Manager agent: Translates user task into a technical specification."""
    model = get_model()
    prompt = [
        SystemMessage(content="You are an expert Product Manager. Create a concise but thorough technical specification for the user's request."),
        HumanMessage(content=state["task"])
    ]
    response = model.invoke(prompt)
    
    return Command(
        goto="developer",
        update={
            "specification": response.content,
            "messages": [response]
        }
    )

def developer_agent(state: AgentState) -> Command[Literal["qa"]]:
    """Developer agent: Writes Python code based on the specification."""
    model = get_model()
    prompt = [
        SystemMessage(content=f"You are a Senior Python Developer. Write code that implements the following specification:\n\n{state['specification']}"),
        HumanMessage(content="Please provide only the Python code.")
    ]
    if state.get("qa_feedback"):
        prompt.append(HumanMessage(content=f"Previous QA Feedback (please fix these issues):\n{state['qa_feedback']}"))
        
    response = model.invoke(prompt)
    
    return Command(
        goto="qa",
        update={
            "code_draft": response.content,
            "messages": [response]
        }
    )

def qa_agent(state: AgentState) -> Command[Literal["developer", "__end__"]]:
    """QA agent: Reviews code against the specification."""
    model = get_model()
    structured_model = model.with_structured_output(QAResult)
    
    prompt = [
        SystemMessage(content="You are an expert QA Engineer. Review the code against the provided specification. Determine if it passes and provide feedback."),
        HumanMessage(content=f"Specification:\n{state['specification']}\n\nCode Draft:\n{state['code_draft']}")
    ]
    
    result = structured_model.invoke(prompt)
    
    # Using "__end__" is the Command equivalent of returning to END
    goto = "__end__" if result.passes else "developer"
    
    return Command(
        goto=goto,
        update={
            "qa_feedback": result.feedback,
            "messages": [HumanMessage(content=f"QA Review Result (Pass: {result.passes}): {result.feedback}")]
        }
    )
