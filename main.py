from llm_chatbot_app.adapters.api.http_api import create_app
from llm_chatbot_app.adapters.llm_client import LangChainLLMGateway, OpenAILLMGateway

app = create_app(OpenAILLMGateway(), LangChainLLMGateway())