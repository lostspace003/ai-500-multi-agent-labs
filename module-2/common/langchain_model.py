"""Part 7: a LangChain chat model on the same Foundry deployment as the Agent Framework parts (keyless)."""
from azure.identity import AzureCliCredential, get_bearer_token_provider
from langchain_openai import ChatOpenAI

from .clients import ENDPOINT, MODEL

# The project endpoint is https://<resource>.services.ai.azure.com/api/projects/<project>.
# The same resource serves the OpenAI v1 API at https://<resource>.openai.azure.com/openai/v1/
RESOURCE = ENDPOINT.split("//")[1].split(".")[0]
BASE_URL = f"https://{RESOURCE}.openai.azure.com/openai/v1/"


def make_chat_model():
    """ChatOpenAI on the Foundry deployment with a Microsoft Entra token (az login), no API key."""
    token_provider = get_bearer_token_provider(AzureCliCredential(), "https://cognitiveservices.azure.com/.default")
    return ChatOpenAI(base_url=BASE_URL, api_key=token_provider, model=MODEL)
