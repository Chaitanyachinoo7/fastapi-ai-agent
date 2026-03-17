from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferWindowMemory
from app.agent.tools import TOOLS
from app.core.config import get_settings

settings = get_settings()

SYSTEM_PROMPT = """You are a helpful AI assistant with access to tools.
You can search the web, do calculations, check weather, and summarize URLs.
Always be concise, accurate, and cite your sources when using tools.
If you are unsure about something, say so — do not hallucinate facts.
Keep responses clear and actionable."""


def build_prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])


def create_agent() -> AgentExecutor:
    llm = ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
    )
    prompt = build_prompt()
    agent = create_openai_tools_agent(llm, TOOLS, prompt)
    return AgentExecutor(
        agent=agent,
        tools=TOOLS,
        verbose=settings.debug,
        max_iterations=5,
        handle_parsing_errors=True,
    )


class AIAgent:
    """Stateful AI agent with per-session conversation memory."""

    def __init__(self):
        self.sessions: dict[str, AgentExecutor] = {}

    def get_session(self, session_id: str) -> AgentExecutor:
        if session_id not in self.sessions:
            memory = ConversationBufferWindowMemory(
                memory_key="chat_history",
                return_messages=True,
                k=10,
            )
            llm = ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=settings.temperature,
                max_tokens=settings.max_tokens,
            )
            prompt = build_prompt()
            agent = create_openai_tools_agent(llm, TOOLS, prompt)
            self.sessions[session_id] = AgentExecutor(
                agent=agent,
                tools=TOOLS,
                memory=memory,
                verbose=settings.debug,
                max_iterations=5,
                handle_parsing_errors=True,
            )
        return self.sessions[session_id]

    async def run(self, message: str, session_id: str) -> dict:
        executor = self.get_session(session_id)
        result = await executor.ainvoke({"input": message})
        return {
            "reply": result["output"],
            "tool_calls": result.get("intermediate_steps", []),
        }

    def clear_session(self, session_id: str):
        self.sessions.pop(session_id, None)

    def list_sessions(self) -> list[str]:
        return list(self.sessions.keys())
