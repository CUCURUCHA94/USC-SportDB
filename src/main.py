## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
from logs import log_rel, log_main
import postgres as pg
import consultas as cs
import consultas_mongodb as cm
import analisis as an
import asyncio
import time
import os

## -- ## -- ## -- ## --| FUNCIONES |-- ## -- ## -- ## -- ##
async def inicializar_relacional(pool) -> None:
    await pg.inicializar_db(
        pool, 'schema_rel.sql', 'RELACIONAL', log_rel
    )


async def importar_relacional(pool) -> None:
    ruta_src = os.path.dirname(os.path.abspath(__file__))
    ruta_raiz = os.path.dirname(ruta_src)
    ruta_data = os.path.join(ruta_raiz, 'data', 'relacional')
    orden_csv = [
        'campus.csv', 'instalacion.csv', 'usuario.csv', 'monitor.csv',
        'deportista.csv', 'disciplina.csv', 'actividad.csv',
        'material.csv', 'inscripcion.csv', 'utiliza.csv'
    ]
    await pg.cargarcsv(
        pool, ruta_data, 'relacional', log_rel, orden_csv
    )


## -- ## -- ## -- ## --| MAIN |-- ## -- ## -- ## -- ##
async def main():
    t_inicio_total = time.perf_counter()
    tiempos = {}
    pool = None

    try:
        pool = await pg.crear_pool()
        if not pool:
            raise RuntimeError('No se pudo conectar a PostgreSQL')

        t_inicializacion = time.perf_counter()
        await inicializar_relacional(pool)
        tiempos["inicializar_relacional"] = (
            time.perf_counter() - t_inicializacion
        )

        t_importacion = time.perf_counter()
        await importar_relacional(pool)
        tiempos["importar_relacional"] = (
            time.perf_counter() - t_importacion
        )

        t_consultas = time.perf_counter()
        await cs.consultas_sql(pool)
        tiempos["consultas_relacional"] = (
            time.perf_counter() - t_consultas
        )

        #----| CONSULTAS MONGODB
        t_mongodb = time.perf_counter()
        resultados_mongodb = await cm.consultas_mongodb()
        cm.exportar_resultados_mongodb(resultados_mongodb)
        tiempos["consultas_mongodb"] = time.perf_counter() - t_mongodb

        #----| GRAFICAS DEL CSV
        t_graficas = time.perf_counter()
        script_dir = os.path.dirname(os.path.abspath(__file__))
        ruta_raiz = os.path.dirname(script_dir)
        csv_path = os.path.normpath(os.path.join(ruta_raiz, 'consultas', 'resultados_sql.csv'))
        carpeta_salida = os.path.normpath(os.path.join(ruta_raiz, 'data', 'graficas'))
        an.generar_graficas(csv_path=csv_path, carpetaSalida=carpeta_salida)
        tiempos["graficas"] = time.perf_counter() - t_graficas


   # except Exception as e:
    #    log_main.error(f'[MAIN] --> Error al inicializar BD: {e}')
     #   return

    except Exception as e:
        import traceback
        traceback.print_exc()
        log_main.error(f'[MAIN] --> Error: {e}')
        raise

    finally:
        if pool:
            await pool.close()

    #TODO: Hacer tiempos bonitos
    tiempos['main_total'] = time.perf_counter() - t_inicio_total
    for clave, valor in tiempos.items():
        print(f'{clave} : {valor:.4f} s')

if __name__ == '__main__':
    import asyncio
    asyncio.run(main()) 
