from tools.search_docs import search_docs
from tools.query_data import query_data
from tools.web_search import web_search

TOOL_REGISTRY = {
    "search_docs": search_docs,
    "query_data": query_data,
    "web_search": web_search,
}
