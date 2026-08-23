import json
from pathlib import Path

import ollama


MODEL = "qwen3:4b"

DATA_DIR = Path("data")
OUTPUT_FILE = DATA_DIR / "full_graph.json"

CHUNK_SIZE = 2000


SYSTEM_PROMPT = """
You are a knowledge graph extraction system.

Extract entities and relationships from the supplied text.

Return ONLY valid JSON.

Do NOT summarize.
Do NOT explain.
Do NOT output markdown.

Use exactly this structure:

{
  "entities": [
    {
      "id": "unique_id",
      "name": "Entity Name",
      "type": "Person"
    }
  ],
  "relationships": [
    {
      "source": "entity_id",
      "relationship": "RELATIONSHIP_TYPE",
      "target": "entity_id"
    }
  ]
}

Allowed entity types:

Person
Organization
Place
Concept
Event
Work

Allowed relationships:

WORKED_AT
STUDIED_AT
BORN_IN
DIED_IN
DEVELOPED
CONTRIBUTED_TO
FOUNDED
RELATED_TO

Rules:

1. Only extract facts explicitly supported by the text.
2. Do not invent facts.
3. Use the same ID for the same entity when possible.
4. Entity IDs must be lowercase with underscores.
5. Relationships must reference existing entity IDs.
6. Prefer accurate relationships over speculative ones.
"""


def extract_chunk(text):

    response = ollama.chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": text,
            },
        ],
        format="json",
        options={
            "temperature": 0,
        },
    )

    return json.loads(
        response["message"]["content"]
    )


def process_file(path):

    print(f"\nProcessing: {path.name}")

    text = path.read_text(
        encoding="utf-8"
    )

    chunks = [
        text[i:i + CHUNK_SIZE]
        for i in range(
            0,
            len(text),
            CHUNK_SIZE
        )
    ]

    print(
        f"Characters: {len(text):,}"
    )

    print(
        f"Chunks: {len(chunks)}"
    )

    all_entities = []
    all_relationships = []

    for i, chunk in enumerate(chunks):

        print(
            f"  Chunk {i + 1}/{len(chunks)}..."
        )

        try:

            graph = extract_chunk(chunk)

            all_entities.extend(
                graph.get("entities", [])
            )

            all_relationships.extend(
                graph.get("relationships", [])
            )

        except Exception as e:

            print(
                f"  ERROR: {e}"
            )

    return {
        "entities": all_entities,
        "relationships": all_relationships,
    }


def main():

    files = list(
        DATA_DIR.glob("*.txt")
    )

    # Don't accidentally process unrelated files.
    files = [
        f for f in files
        if f.name in {
            "albert_einstein.txt"
            # "theory_of_relativity.txt",
            # "max_planck.txt",
            # "niels_bohr.txt",
            # "quantum_mechanics.txt",
        }
    ]

    combined = {
        "entities": [],
        "relationships": [],
    }

    for file in files:

        graph = process_file(file)

        combined["entities"].extend(
            graph["entities"]
        )

        combined["relationships"].extend(
            graph["relationships"]
        )

    OUTPUT_FILE.write_text(
        json.dumps(
            combined,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\n==========================")
    print("EXTRACTION COMPLETE")
    print("==========================")

    print(
        f"Total entities: "
        f"{len(combined['entities'])}"
    )

    print(
        f"Total relationships: "
        f"{len(combined['relationships'])}"
    )

    print(
        f"\nSaved to: {OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()