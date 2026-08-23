import json
import re
from pathlib import Path

from neo4j import GraphDatabase


URI = "bolt://localhost:7687"
AUTH = ("neo4j", "password123")

GRAPH_FILE = Path("data/full_graph.json")

ALLOWED_ENTITY_TYPES = {
    "Person",
    "Organization",
    "Place",
    "Concept",
    "Event",
    "Work",
}


def slugify(value):
    value = str(value).strip().lower()
    return re.sub(r"[^a-z0-9]+", "_", value).strip("_")


def normalize_entity(entity):
    if isinstance(entity, str):
        entity = {"name": entity}

    if not isinstance(entity, dict):
        return None

    name = entity.get("name") or entity.get("id")
    entity_id = slugify(entity.get("id") or name or "")
    if not name or not entity_id:
        return None

    entity_type = str(entity.get("type", "Concept")).title()
    if entity_type not in ALLOWED_ENTITY_TYPES:
        entity_type = "Concept"

    return {
        "id": entity_id,
        "name": str(name),
        "type": entity_type,
    }


def normalize_relationship(relationship):
    if not isinstance(relationship, dict):
        return None

    source = next(
        (relationship.get(key) for key in ("source", "source_id", "subject", "from")
         if relationship.get(key)),
        None,
    )
    target = next(
        (relationship.get(key) for key in ("target", "target_id", "object", "to")
         if relationship.get(key)),
        None,
    )
    relationship_type = next(
        (relationship.get(key) for key in
         ("relationship", "relationship_type", "relation", "type", "predicate")
         if relationship.get(key)),
        None,
    )

    relationship_type = slugify(relationship_type).upper() if relationship_type else ""
    if not source or not target or not relationship_type:
        return None

    return {
        "source": slugify(source),
        "target": slugify(target),
        "relationship": relationship_type,
    }


def create_entity(tx, entity):
    entity_type = entity["type"]

    # Entity types come from our controlled list,
    # so using them as Neo4j labels is safe here.
    query = f"""
    MERGE (n:{entity_type} {{id: $id}})
    SET n.name = $name
    """

    tx.run(
        query,
        id=entity["id"],
        name=entity["name"],
    )


def create_relationship(tx, relationship):

    query = f"""
    MATCH (source {{id: $source}})
    MATCH (target {{id: $target}})
    MERGE (source)-[:{relationship["relationship"]}]->(target)
    """

    tx.run(
        query,
        source=relationship["source"],
        target=relationship["target"],
    )


def main():

    graph = json.loads(
        GRAPH_FILE.read_text(
            encoding="utf-8"
        )
    )

    driver = GraphDatabase.driver(
        URI,
        auth=AUTH
    )

    entities = [
        entity
        for raw_entity in graph.get("entities", [])
        if (entity := normalize_entity(raw_entity)) is not None
    ]
    entity_ids = {entity["id"] for entity in entities}
    relationships = [
        relationship
        for raw_relationship in graph.get("relationships", [])
        if (relationship := normalize_relationship(raw_relationship)) is not None
        and relationship["source"] in entity_ids
        and relationship["target"] in entity_ids
    ]

    with driver.session() as session:

        # Create nodes
        for entity in entities:
            session.execute_write(
                create_entity,
                entity
            )

        # Create relationships
        for relationship in relationships:
            session.execute_write(
                create_relationship,
                relationship
            )

    driver.close()

    print("Knowledge graph loaded into Neo4j.")
    print(
        f"Entities: {len(entities)}"
    )
    print(
        f"Relationships: {len(relationships)}"
    )


if __name__ == "__main__":
    main()