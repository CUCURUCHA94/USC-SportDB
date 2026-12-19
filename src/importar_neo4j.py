import config as cf
import asyncio

async def importar_neo4j():
    """
    Importa os datos de PostgreSQL a Neo4J executando o ficheiro importar.cypher.
    """
    proceso = await asyncio.create_subprocess_exec( "docker", "exec", cf.NEO4J_CONTAINER, "cypher-shell", "-u", cf.NEO4J_USER, "-p", cf.NEO4J_PASSWORD, "-f", cf.NEO4J_IMPORT )
    codigo = await proceso.wait()

    if codigo != 0:
        raise RuntimeError("Error ao importar os datos en Neo4J")

    print("[NEO4J] Importación completada correctamente.")
