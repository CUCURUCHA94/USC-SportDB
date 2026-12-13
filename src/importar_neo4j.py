import asyncio


async def importar_neo4j():
    """
    Importa os datos de PostgreSQL a Neo4J
    executando o ficheiro importar.cypher.
    """

    proceso = await asyncio.create_subprocess_exec(
        "docker", "exec", "edge-neo4j",
        "cypher-shell",
        "-u", "neo4j",
        "-p", "pwalumnobd",
        "-f", "/plugins/importar.cypher"
    )

    codigo = await proceso.wait()

    if codigo != 0:
        raise RuntimeError("Error ao importar os datos en Neo4J")

    print("[NEO4J] Importación completada correctamente.")
