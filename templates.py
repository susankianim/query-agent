from dataclasses import dataclass
from typing import Any, Dict, List


SPARQL_PREFIXES = """
PREFIX onto: <http://example.org/ontology/>
PREFIX res: <http://example.org/resource/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""


@dataclass
class QueryTemplate:
    template_id: str
    question_type: str
    description: str
    required_parameters: List[str]
    examples: List[str]
    sparql: str


def sparql_literal(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def validate_year(value: Any) -> int:
    try:
        year = int(value)
    except Exception as exc:
        raise ValueError("Year must be an integer.") from exc

    if year < 1800 or year > 2100:
        raise ValueError("Year is outside the accepted range.")

    return year


TEMPLATES: Dict[str, QueryTemplate] = {
    "list_patents": QueryTemplate(
        template_id="list_patents",
        question_type="simple_retrieval",
        description="List patents in the knowledge graph.",
        required_parameters=[],
        examples=[
            "Show all patents.",
            "What patents are available?",
            "List some patents in the graph.",
        ],
        sparql=SPARQL_PREFIXES
        + """
SELECT ?patent ?title ?filedOn
WHERE {
    ?patent a onto:Patent ;
            onto:hasTitle ?title .

    OPTIONAL {
        ?patent onto:filedOn ?filedOn .
    }
}
ORDER BY ?title
LIMIT 20
""",
    ),
    "patents_after_year": QueryTemplate(
        template_id="patents_after_year",
        question_type="filtered_query",
        description="Find patents filed after a specific year.",
        required_parameters=["year"],
        examples=[
            "Which patents were filed after 2017?",
            "Show documents after 2016.",
            "Find patents newer than 2015.",
        ],
        sparql=SPARQL_PREFIXES
        + """
SELECT ?patent ?title ?filedOn
WHERE {
    ?patent a onto:Patent ;
            onto:hasTitle ?title ;
            onto:filedOn ?filedOn .

    FILTER (?filedOn > "__YEAR__-12-31"^^xsd:date)
}
ORDER BY ?filedOn
LIMIT 20
""",
    ),
    "patents_by_technology": QueryTemplate(
        template_id="patents_by_technology",
        question_type="filtered_query",
        description="Find patents related to a specific technology.",
        required_parameters=["technology"],
        examples=[
            "Which patents are about sensor?",
            "Show patents related to machine learning.",
            "Find documents about radar.",
        ],
        sparql=SPARQL_PREFIXES
        + """
SELECT ?patent ?title ?technology ?technologyLabel
WHERE {
    ?patent a onto:Patent ;
            onto:hasTitle ?title ;
            onto:hasTechnology ?technology .

    OPTIONAL {
        ?technology rdfs:label ?technologyLabel .
    }

    FILTER (
        CONTAINS(LCASE(STR(?technology)), LCASE(__TECHNOLOGY__))
        ||
        CONTAINS(LCASE(STR(?technologyLabel)), LCASE(__TECHNOLOGY__))
    )
}
ORDER BY ?title
LIMIT 20
""",
    ),
    "find_inventors_by_patent_title": QueryTemplate(
        template_id="find_inventors_by_patent_title",
        question_type="relational_query",
        description="Find inventors of a patent by matching the patent title.",
        required_parameters=["title"],
        examples=[
            "Who invented Vehicle extreme temperature safety systems and methods?",
            "Who are the inventors of Charging system and charging method?",
            "Find the inventor of Power control device for vehicle.",
        ],
        sparql=SPARQL_PREFIXES
        + """
SELECT ?patent ?title ?inventor ?inventorName
WHERE {
    ?patent a onto:Patent ;
            onto:hasTitle ?title ;
            onto:hasInventor ?inventor .

    OPTIONAL {
        ?inventor rdfs:label ?inventorName .
    }

    FILTER (CONTAINS(LCASE(STR(?title)), LCASE(__TITLE__)))
}
ORDER BY ?inventorName
LIMIT 20
""",
    ),
    "count_patents_by_technology": QueryTemplate(
        template_id="count_patents_by_technology",
        question_type="counting_query",
        description="Count patents related to a specific technology.",
        required_parameters=["technology"],
        examples=[
            "How many patents are about sensor?",
            "Count patents related to lidar.",
            "How many documents use machine learning?",
        ],
        sparql=SPARQL_PREFIXES
        + """
SELECT (COUNT(DISTINCT ?patent) AS ?count)
WHERE {
    ?patent a onto:Patent ;
            onto:hasTechnology ?technology .

    OPTIONAL {
        ?technology rdfs:label ?technologyLabel .
    }

    FILTER (
        CONTAINS(LCASE(STR(?technology)), LCASE(__TECHNOLOGY__))
        ||
        CONTAINS(LCASE(STR(?technologyLabel)), LCASE(__TECHNOLOGY__))
    )
}
""",
    ),
}


def get_template_catalog() -> List[Dict[str, Any]]:
    catalog = []

    for template in TEMPLATES.values():
        catalog.append(
            {
                "template_id": template.template_id,
                "question_type": template.question_type,
                "description": template.description,
                "required_parameters": template.required_parameters,
                "examples": template.examples,
            }
        )

    return catalog


def validate_required_parameters(template: QueryTemplate, parameters: Dict[str, Any]) -> None:
    for parameter in template.required_parameters:
        if parameter not in parameters:
            raise ValueError(f"Missing required parameter: {parameter}")

        if parameters[parameter] is None:
            raise ValueError(f"Parameter cannot be None: {parameter}")

        if str(parameters[parameter]).strip() == "":
            raise ValueError(f"Parameter cannot be empty: {parameter}")


def render_query(template_id: str, parameters: Dict[str, Any]) -> str:
    if template_id not in TEMPLATES:
        raise ValueError(f"Unknown template_id: {template_id}")

    template = TEMPLATES[template_id]
    validate_required_parameters(template, parameters)

    query = template.sparql

    if "__YEAR__" in query:
        year = validate_year(parameters["year"])
        query = query.replace("__YEAR__", str(year))

    if "__TECHNOLOGY__" in query:
        technology = sparql_literal(str(parameters["technology"]))
        query = query.replace("__TECHNOLOGY__", technology)

    if "__TITLE__" in query:
        title = sparql_literal(str(parameters["title"]))
        query = query.replace("__TITLE__", title)

    return query