from typing import Any, Dict
from SPARQLWrapper import SPARQLWrapper, JSON


class FusekiClient:
    def __init__(self, query_endpoint: str):
        self.query_endpoint = query_endpoint

    def execute_select(self, query: str) -> Dict[str, Any]:
        sparql = SPARQLWrapper(self.query_endpoint)
        sparql.setQuery(query)
        sparql.setReturnFormat(JSON)

        return sparql.query().convert()