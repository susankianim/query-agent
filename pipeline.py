import json
from typing import Any, Dict

from fuseki_client import FusekiClient
from llm_client import LLMClient
from templates import TEMPLATES, get_template_catalog, render_query


ONTOLOGY_SUMMARY = """
The knowledge graph is about patents and technologies.

Main classes and concepts:
- onto:Patent
- onto:Technology
- Technology subclasses include artificial intelligence, electronic components, and vehicle communication.

Important predicates:
- onto:hasTitle: connects a patent to its title.
- onto:filedOn: connects a patent to its filing date.
- onto:hasInventor: connects a patent to its inventor.
- onto:ownedBy: connects a patent to an organization.
- onto:hasTechnology: connects a patent to a technology.
- rdfs:label: stores readable names for inventors, organizations, and technologies.

Known technology labels include:
- sensor
- machine learning
- deep learning
- neural network
- autonomous driving
- camera
- radar
- lidar
- gps
- geo
- cloud computing
- smart traffic
- v2v
- v2x
"""


class QueryPipeline:
    def __init__(self, llm_client: LLMClient, fuseki_client: FusekiClient):
        self.llm_client = llm_client
        self.fuseki_client = fuseki_client

    def run(self, user_question: str) -> Dict[str, Any]:
        selection = self.select_template(user_question)

        template_id = selection["template_id"]
        parameters = selection.get("parameters", {})

        if template_id not in TEMPLATES:
            raise ValueError(f"Invalid template selected by LLM: {template_id}")

        sparql_query = render_query(template_id, parameters)
        raw_result = self.fuseki_client.execute_select(sparql_query)

        final_answer = self.generate_answer(
            user_question=user_question,
            template_id=template_id,
            sparql_query=sparql_query,
            raw_result=raw_result,
        )

        return {
            "question": user_question,
            "template_id": template_id,
            "parameters": parameters,
            "sparql_query": sparql_query,
            "raw_result": raw_result,
            "final_answer": final_answer,
        }

    def select_template(self, user_question: str) -> Dict[str, Any]:
        system_prompt = """
You are a controlled query planner for a template-based SPARQL QA system.

You must not generate SPARQL.
You must only select one of the available templates.
You must extract only the parameters required by the selected template.

Return only valid JSON.
Do not include markdown.
Do not include explanations.

The JSON format must be:
{
  "template_id": "one_of_the_allowed_template_ids",
  "parameters": {
    "parameter_name": "parameter_value"
  }
}
"""

        user_prompt = json.dumps(
            {
                "user_question": user_question,
                "ontology_summary": ONTOLOGY_SUMMARY,
                "available_templates": get_template_catalog(),
                "selection_rules": [
                    "Use list_patents for broad requests asking to show patents.",
                    "Use patents_after_year when the question asks for patents after a year.",
                    "Use patents_by_technology when the question asks to list patents about a technology.",
                    "Use find_inventors_by_patent_title when the question asks who invented a patent or asks for inventors.",
                    "Use count_patents_by_technology when the question asks how many patents are about a technology.",
                    "If the question is in Persian, still return English JSON keys and English template_id.",
                ],
            },
            ensure_ascii=False,
        )

        content = self.llm_client.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.0,
        )

        parsed = self.parse_json_response(content)

        if "template_id" not in parsed:
            raise ValueError("LLM response does not contain template_id.")

        if "parameters" not in parsed:
            parsed["parameters"] = {}

        return parsed

    def generate_answer(
        self,
        user_question: str,
        template_id: str,
        sparql_query: str,
        raw_result: Dict[str, Any],
    ) -> str:
        system_prompt = """
You are a natural language answer generator for a knowledge graph QA system.

Use only the provided SPARQL result.
Do not invent information.
If the result is empty, say that no matching data was found.
Answer in the same language as the user's question.
Keep the answer short and clear.
"""

        user_prompt = json.dumps(
            {
                "user_question": user_question,
                "selected_template_id": template_id,
                "sparql_query": sparql_query,
                "raw_sparql_result": raw_result,
            },
            ensure_ascii=False,
        )

        return self.llm_client.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.2,
        )

    @staticmethod
    def parse_json_response(content: str) -> Dict[str, Any]:
        cleaned = content.strip()

        if cleaned.startswith("```"):
            cleaned = cleaned.replace("```json", "").replace("```", "").strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON returned by LLM: {cleaned}") from exc