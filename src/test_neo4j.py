from neo4j import GraphDatabase

URI = "bolt://localhost:7687"
AUTH = ("neo4j", "password123")

driver = GraphDatabase.driver(URI, auth=AUTH)

with driver.session() as session:
    result = session.run(
        "RETURN 'Python connected to Neo4j!' AS message"
    )

    print(result.single()["message"])

driver.close()