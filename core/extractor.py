#Here we are implimenting the actionablesteps, decision , question.

from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda,RunnablePassthrough
from dotenv import load_dotenv
load_dotenv()

def get_llm():
    return init_chat_model("gemini-3.5-flash-lite",model_provider="google_genai")



def build_chain(system_prompt:str) :

    llm = get_llm()

    return (RunnablePassthrough() | RunnableLambda(lambda x : {"text": x}) | ChatPromptTemplate.from_messages(
        [("system",system_prompt),("human","{text}")]
    ) | llm | StrOutputParser())


def extract_action_items(transcript : str) -> str:
    chain = build_chain("You are an expert meeting analyst. " \
    "From the meeting transcript, extract all the action items for each provide task description, " \
    "owner who is responsible, deadline if mentioned else write not specified. " \
    "Format as numbered list if none found, say no action item found")

    return chain.invoke({"text": transcript})

def extract_key_decisions(transcript: str) -> str:
    chain = build_chain(
        "You are an expert meeting analyst. From the meeting transcript, "
        "extract all key decisions made. Format as a numbered list. "
        "If none found say 'No key decisions found.'"
    )
    return chain.invoke({"text": transcript})


def extract_questions(transcript: str) -> str:
    chain = build_chain(
        "From the meeting transcript, extract all unresolved questions "
        "or topics needing follow-up. Format as a numbered list. "
        "If none found say 'No open questions found.'"
    )
    return chain.invoke({"text": transcript})

