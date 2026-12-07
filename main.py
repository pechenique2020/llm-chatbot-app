from llm_chatbot_app.adapters.api.http_api import create_app
from llm_chatbot_app.adapters.llm_client import LangChainLLMGateway, OpenAILLMGateway

openai_gateway = OpenAILLMGateway()
app = create_app(
    openai_gateway,
    LangChainLLMGateway(),
    openai_gateway,
    streaming_gateway=openai_gateway,
    image_gateway=openai_gateway,
)