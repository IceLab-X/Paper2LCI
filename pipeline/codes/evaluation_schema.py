"""
JSON schemas for OpenAI Structured Outputs used in Stage 5 evaluation and Stage 4.5 flow list.
"""

EVALUATION_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "lca_evaluation_result",
        "strict": True,  # enforce strict schema adherence
        "schema": {
            "type": "object",
            "properties": {
                "scores": {
                    "type": "object",
                    "properties": {
                        "groundedness": {
                            "type": "number",
                            "description": "Groundedness score (1-5)"
                        },
                        "coverage": {
                            "type": "number",
                            "description": "Coverage score (1-5)"
                        },
                        "consistency": {
                            "type": "number",
                            "description": "Consistency score (1-5)"
                        },
                        "accuracy": {
                            "type": "number",
                            "description": "Accuracy score (1-5)"
                        },
                        "traceability": {
                            "type": "number",
                            "description": "Traceability score (1-5)"
                        }
                    },
                    "required": ["groundedness", "coverage", "consistency", "accuracy", "traceability"],
                    "additionalProperties": False
                },
                "total": {
                    "type": "number",
                    "description": "Weighted total score (20-100)"
                },
                "critique_list": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "dimension": {
                                "type": "string",
                                "enum": ["groundedness", "coverage", "consistency", "accuracy", "traceability"],
                                "description": "Evaluation dimension this critique belongs to"
                            },
                            "table_row_identifier": {
                                "type": "string",
                                "description": "Identifier of the affected table row"
                            },
                            "issue": {
                                "type": "string",
                                "description": "Description of the issue"
                            },
                            "paper_locator": {
                                "type": "string",
                                "description": "Location in the paper (e.g. Table 2, Section 3.1)"
                            },
                            "suggested_fix": {
                                "type": "string",
                                "description": "Suggested correction"
                            }
                        },
                        "required": ["dimension", "table_row_identifier", "issue", "paper_locator", "suggested_fix"],
                        "additionalProperties": False
                    }
                },
                "notes": {
                    "type": "string",
                    "description": "Additional notes"
                }
            },
            "required": ["scores", "total", "critique_list", "notes"],
            "additionalProperties": False
        }
    }
}

# Only covers the LLM-generated portion; metadata fields are appended by code afterwards.
FLOW_LIST_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "paper_flow_list",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "total_flows": {
                    "type": "number",
                    "description": "Total number of flows"
                },
                "flows": {
                    "type": "array",
                    "description": "List of LCI flows reported in the paper",
                    "items": {
                        "type": "object",
                        "properties": {
                            "flow_name": {
                                "type": "string",
                                "description": "Canonical flow name"
                            },
                            "aliases": {
                                "type": "array",
                                "description": "Alternative names (may be empty)",
                                "items": {
                                    "type": "string"
                                }
                            },
                            "locator": {
                                "type": "string",
                                "description": "Location in the paper (e.g. Table 3, Section 2)"
                            },
                            "source_type": {
                                "type": "string",
                                "enum": ["table", "text", "figure"],
                                "description": "Where the flow data was found"
                            }
                        },
                        "required": ["flow_name", "aliases", "locator", "source_type"],
                        "additionalProperties": False
                    }
                }
            },
            "required": ["total_flows", "flows"],
            "additionalProperties": False
        }
    }
}
