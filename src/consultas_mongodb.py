## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
from logs import log_consultas
import config as cf
import consultas as cs
from motor.motor_asyncio import AsyncIOMotorClient
import asyncio
import csv
import copy
import json
import os
import random
import time


MONGODB_PIPELINES = {
    'ocupacion_actividades': (
        'actividades',
        [
            {
                '$project': {
                    '_id': 0,
                    'id_actividad': 1,
                    'nombre': '$actividad.nombre',
                    'plazas': '$actividad.plazas',
                    'inscritos': {
                        '$size': {'$ifNull': ['$inscripciones', []]}
                    },
                }
            },
            {
                '$set': {
                    'plazas_libres': {
                        '$subtract': ['$plazas', '$inscritos']
                    },
                    'ocupacion_pct': {
                        '$cond': [
                            {'$gt': ['$plazas', 0]},
                            {
                                '$multiply': [
                                    {'$divide': ['$inscritos', '$plazas']},
                                    100,
                                ]
                            },
                            0,
                        ]
                    },
                }
            },
            {'$sort': {'ocupacion_pct': -1}},
        ],
    ),
    'instalaciones_material': (
        'instalaciones',
        [
            {'$unwind': '$materiales'},
            {'$unwind': '$materiales.utilizaciones'},
            {
                '$group': {
                    '_id': {
                        'id_instalacion': '$id_instalacion',
                        'nombre': '$instalacion.nombre',
                        'id_actividad': (
                            '$materiales.utilizaciones.id_actividad'
                        ),
                    },
                    'total_utilizado': {
                        '$sum': (
                            '$materiales.utilizaciones.cantidad_utilizada'
                        )
                    },
                }
            },
            {'$match': {'total_utilizado': {'$gt': 10}}},
            {
                '$group': {
                    '_id': {
                        'id_instalacion': '$_id.id_instalacion',
                        'nombre': '$_id.nombre',
                    },
                    'num_actividades': {'$sum': 1},
                    'total_utilizado': {'$sum': '$total_utilizado'},
                    'promedio_utilizado': {'$avg': '$total_utilizado'},
                }
            },
            {
                '$project': {
                    '_id': 0,
                    'id_instalacion': '$_id.id_instalacion',
                    'nombre': '$_id.nombre',
                    'num_actividades': 1,
                    'total_utilizado': 1,
                    'promedio_utilizado': 1,
                }
            },
            {'$sort': {'total_utilizado': -1}},
            {'$limit': 10},
        ],
    ),
    'disciplina_descendiente': (
        'disciplinas',
        [
            {'$match': {'id_disciplina': 1}},
            {
                '$graphLookup': {
                    'from': 'disciplinas',
                    'startWith': '$id_disciplina',
                    'connectFromField': 'id_disciplina',
                    'connectToField': 'disciplina_padre',
                    'as': 'descendientes',
                    'depthField': 'profundidad',
                }
            },
            {
                '$project': {
                    'disciplinas': {
                        '$concatArrays': [
                            [{
                                'id_disciplina': '$id_disciplina',
                                'nombre': '$nombre',
                                'profundidad': 1,
                            }],
                            {
                                '$map': {
                                    'input': '$descendientes',
                                    'as': 'd',
                                    'in': {
                                        'id_disciplina': '$$d.id_disciplina',
                                        'nombre': '$$d.nombre',
                                        'profundidad': {
                                            '$add': ['$$d.profundidad', 2]
                                        },
                                    },
                                }
                            },
                        ]
                    }
                }
            },
            {'$unwind': '$disciplinas'},
            {
                '$lookup': {
                    'from': 'actividades',
                    'localField': 'disciplinas.id_disciplina',
                    'foreignField': 'disciplina.id_disciplina',
                    'as': 'actividades',
                }
            },
            {
                '$group': {
                    '_id': {
                        'profundidad': '$disciplinas.profundidad',
                        'id_disciplina': '$disciplinas.id_disciplina',
                        'nombre': '$disciplinas.nombre',
                    },
                    'num_actividades': {
                        '$sum': {'$size': '$actividades'}
                    },
                }
            },
            {
                '$sort': {
                    '_id.profundidad': -1,
                    'num_actividades': -1,
                }
            },
            {
                '$group': {
                    '_id': '$_id.profundidad',
                    'disciplina': {'$first': '$_id.nombre'},
                    'id_disciplina': {'$first': '$_id.id_disciplina'},
                    'num_actividades': {'$first': '$num_actividades'},
                }
            },
            {
                '$project': {
                    '_id': 0,
                    'profundidad': '$_id',
                    'id_disciplina': 1,
                    'disciplina': 1,
                    'num_actividades': 1,
                }
            },
            {'$sort': {'profundidad': 1}},
        ],
    ),
    'disciplina_ascendente': (
        'actividades',
        [
            {'$match': {'disciplina.id_disciplina': 2}},
            {
                '$set': {
                    'inscritos': {
                        '$size': {'$ifNull': ['$inscripciones', []]}
                    },
                    'plazas': '$actividad.plazas',
                }
            },
            {
                '$set': {
                    'ocupacion': {
                        '$cond': [
                            {'$gt': ['$plazas', 0]},
                            {
                                '$multiply': [
                                    {'$divide': ['$inscritos', '$plazas']},
                                    100,
                                ]
                            },
                            0,
                        ]
                    }
                }
            },
            {
                '$lookup': {
                    'from': 'instalaciones',
                    'let': {'actividadId': '$id_actividad'},
                    'pipeline': [
                        {'$unwind': '$materiales'},
                        {'$unwind': '$materiales.utilizaciones'},
                        {
                            '$match': {
                                '$expr': {
                                    '$eq': [
                                        '$materiales.utilizaciones.id_actividad',
                                        '$$actividadId',
                                    ]
                                }
                            }
                        },
                        {
                            '$group': {
                                '_id': None,
                                'total_material': {
                                    '$sum': (
                                        '$materiales.utilizaciones.'
                                        'cantidad_utilizada'
                                    )
                                },
                            }
                        },
                    ],
                    'as': 'consumo',
                }
            },
            {
                '$set': {
                    'material_utilizado': {
                        '$ifNull': [
                            {'$arrayElemAt': ['$consumo.total_material', 0]},
                            0,
                        ]
                    }
                }
            },
            {
                '$sort': {
                    'ocupacion': -1,
                    'material_utilizado': 1,
                }
            },
            {'$limit': 1},
            {
                '$project': {
                    '_id': 0,
                    'id_actividad': 1,
                    'nombre': '$actividad.nombre',
                    'disciplina': '$disciplina.nombre',
                    'plazas': 1,
                    'inscritos': 1,
                    'ocupacion': 1,
                    'material_utilizado': 1,
                }
            },
        ],
    ),
    'actividades_descripcion': (
        'actividades',
        [
            {
                '$match': {
                    'actividad.descripcion': {
                        '$regex': 'de',
                        '$options': 'i',
                    }
                }
            },
            {
                '$group': {
                    '_id': {
                        'instalacion': '$instalacion.nombre',
                        'disciplina': '$disciplina.nombre',
                    },
                    'num_actividades': {'$sum': 1},
                    'promedio_plazas': {'$avg': '$actividad.plazas'},
                }
            },
            {'$match': {'promedio_plazas': {'$gt': 30}}},
            {
                '$project': {
                    '_id': 0,
                    'instalacion': '$_id.instalacion',
                    'disciplina': '$_id.disciplina',
                    'num_actividades': 1,
                    'promedio_plazas': 1,
                }
            },
            {'$sort': {'promedio_plazas': -1}},
            {'$limit': 10},
        ],
    ),
    'material_descripcion': (
        'instalaciones',
        [
            {'$unwind': '$materiales'},
            {
                '$match': {
                    'materiales.descripcion': {
                        '$regex': 'de',
                        '$options': 'i',
                    }
                }
            },
            {
                '$unwind': {
                    'path': '$materiales.utilizaciones',
                    'preserveNullAndEmptyArrays': True,
                }
            },
            {
                '$group': {
                    '_id': {
                        'id_instalacion': '$id_instalacion',
                        'nombre_instalacion': '$instalacion.nombre',
                        'id_material': '$materiales.id_material',
                    },
                    'cantidad_total': {
                        '$first': '$materiales.cantidad_total'
                    },
                    'cantidad_disponible': {
                        '$first': '$materiales.cantidad_disponible'
                    },
                    'cantidad_utilizada': {
                        '$sum': {
                            '$ifNull': [
                                '$materiales.utilizaciones.cantidad_utilizada',
                                0,
                            ]
                        }
                    },
                }
            },
            {
                '$set': {
                    'porcentaje_utilizacion': {
                        '$cond': [
                            {'$gt': ['$cantidad_total', 0]},
                            {
                                '$multiply': [
                                    {
                                        '$divide': [
                                            '$cantidad_utilizada',
                                            '$cantidad_total',
                                        ]
                                    },
                                    100,
                                ]
                            },
                            0,
                        ]
                    }
                }
            },
            {
                '$group': {
                    '_id': {
                        'id_instalacion': '$_id.id_instalacion',
                        'nombre': '$_id.nombre_instalacion',
                    },
                    'num_materiales': {'$sum': 1},
                    'total_material': {'$sum': '$cantidad_total'},
                    'disponible': {'$sum': '$cantidad_disponible'},
                    'utilizado': {'$sum': '$cantidad_utilizada'},
                    'porcentaje_medio': {
                        '$avg': '$porcentaje_utilizacion'
                    },
                }
            },
            {'$sort': {'disponible': -1}},
            {
                '$group': {
                    '_id': None,
                    'instalaciones': {'$push': '$$ROOT'},
                    'max_disponible': {'$max': '$disponible'},
                    'min_disponible': {'$min': '$disponible'},
                }
            },
            {
                '$project': {
                    'resultados': {
                        '$filter': {
                            'input': '$instalaciones',
                            'as': 'i',
                            'cond': {
                                '$or': [
                                    {
                                        '$eq': [
                                            '$$i.disponible',
                                            '$max_disponible',
                                        ]
                                    },
                                    {
                                        '$eq': [
                                            '$$i.disponible',
                                            '$min_disponible',
                                        ]
                                    },
                                ]
                            },
                        }
                    }
                }
            },
            {'$unwind': '$resultados'},
            {
                '$project': {
                    '_id': 0,
                    'instalacion': '$resultados._id.nombre',
                    'id_instalacion': '$resultados._id.id_instalacion',
                    'num_materiales': '$resultados.num_materiales',
                    'total_material': '$resultados.total_material',
                    'disponible': '$resultados.disponible',
                    'utilizado': '$resultados.utilizado',
                    'porcentaje_medio': '$resultados.porcentaje_medio',
                }
            },
        ],
    ),
}

def _reemplazar_valores(valor, reemplazos):
    if isinstance(valor, dict):
        return {
            clave: _reemplazar_valores(contenido, reemplazos)
            for clave, contenido in valor.items()
        }
    if isinstance(valor, list):
        return [_reemplazar_valores(elemento, reemplazos) for elemento in valor]
    return reemplazos.get(valor, valor)


def construir_pipeline(nombre, parametros):
    coleccion, pipeline = MONGODB_PIPELINES[nombre]
    pipeline = copy.deepcopy(pipeline)

    if nombre == 'instalaciones_material':
        pipeline = _reemplazar_valores(pipeline, {10: parametros[0]})
    elif nombre == 'disciplina_descendiente':
        pipeline[0]['$match']['id_disciplina'] = parametros[0]
    elif nombre == 'disciplina_ascendente':
        pipeline[0]['$match'] = {'id_actividad': parametros[0]}
    elif nombre == 'actividades_descripcion':
        pipeline = _reemplazar_valores(
            pipeline, {'de': parametros[0], 30: parametros[1]}
        )
    elif nombre == 'material_descripcion':
        pipeline = _reemplazar_valores(pipeline, {'de': parametros[0]})

    return coleccion, pipeline


async def _ejecutar_pipeline(db, nombre, parametros):
    coleccion, pipeline = construir_pipeline(nombre, parametros)
    inicio = time.perf_counter()
    cursor = db[coleccion].aggregate(pipeline)
    documentos = await cursor.to_list(length=None)
    return (time.perf_counter() - inicio) * 1000, len(documentos)


async def consultas_mongodb():
    """
    Ejecuta el protocolo secuencial y concurrente de MongoDB.
    """
    cliente = AsyncIOMotorClient(
        cf.MONGO_URI,
        serverSelectionTimeoutMS=cf.MONGO_SERVER_SELECTION_TIMEOUT_MS,
    )

    try:
        db = cliente[cf.MONGO_DATABASE]
        await db.command('ping')
        parametros_config = cs.cargar_parametros('param.json')
        param_grid = []
        for nombre in MONGODB_PIPELINES:
            for parametros in parametros_config.get(nombre, [[]]):
                param_grid.append({
                    'nombre': nombre,
                    'parametros': parametros,
                })

        random.seed(204406)
        resultados = []
        trabajos = []
        for opcion in param_grid:
            for _ in range(cf.REPETICIONES):
                trabajos.append(opcion)
        random.shuffle(trabajos)

        mediciones = {}
        for opcion in trabajos:
            nombre = opcion['nombre']
            parametros = opcion['parametros']
            clave = (nombre, json.dumps(parametros, ensure_ascii=False))
            if clave not in mediciones:
                mediciones[clave] = {
                    'nombre': nombre,
                    'parametros': parametros,
                    'tiempos': [],
                    'filas': 0,
                }
            duracion_ms, filas = await _ejecutar_pipeline(
                db, nombre, parametros
            )
            mediciones[clave]['tiempos'].append(duracion_ms)
            mediciones[clave]['filas'] = filas

        for datos in mediciones.values():
            cs.guardar_resultado(
                resultados, 'mongodb', 'secuencial', 'aleatorio', 1,
                datos['nombre'], len(datos['tiempos']), datos['tiempos'],
                datos['filas'], datos['parametros'],
            )

        escenarios = [
            'misma_consulta',
            'consultas_diferentes',
            'aleatorio',
        ]
        for indice, escenario in enumerate(escenarios):
            rng = random.Random(204406 + indice)
            mediciones_concurrentes = {}
            tiempos_grupo = []
            nombres = list(MONGODB_PIPELINES)
            print(f'\n[MONGODB] CONCURRENTE: {escenario}')

            for repeticion in range(cf.REPETICIONES_CONCURRENTES):
                if escenario == 'misma_consulta':
                    nombre = nombres[repeticion % len(nombres)]
                    opciones = [
                        opcion for opcion in param_grid
                        if opcion['nombre'] == nombre
                    ]
                    seleccionadas = [
                        rng.choice(opciones)
                        for _ in range(cf.USUARIOS_SIMULTANEOS)
                    ]
                elif escenario == 'consultas_diferentes':
                    seleccionadas = []
                    seleccionados = rng.sample(
                        nombres,
                        min(cf.USUARIOS_SIMULTANEOS, len(nombres)),
                    )
                    for nombre in seleccionados:
                        opciones = [
                            opcion for opcion in param_grid
                            if opcion['nombre'] == nombre
                        ]
                        seleccionadas.append(rng.choice(opciones))
                else:
                    seleccionadas = [
                        rng.choice(param_grid)
                        for _ in range(cf.USUARIOS_SIMULTANEOS)
                    ]

                inicio_grupo = time.perf_counter()
                respuestas = await asyncio.gather(*[
                    _ejecutar_pipeline(
                        db, opcion['nombre'], opcion['parametros']
                    )
                    for opcion in seleccionadas
                ], return_exceptions=True)
                tiempos_grupo.append(
                    (time.perf_counter() - inicio_grupo) * 1000
                )

                for opcion, respuesta in zip(seleccionadas, respuestas):
                    if isinstance(respuesta, Exception):
                        log_consultas.error(
                            f'[MONGODB {escenario}] --> Error en '
                            f'{opcion["nombre"]}: {respuesta}'
                        )
                        continue
                    duracion_ms, filas = respuesta
                    clave = (
                        opcion['nombre'],
                        json.dumps(
                            opcion['parametros'], ensure_ascii=False
                        ),
                    )
                    if clave not in mediciones_concurrentes:
                        mediciones_concurrentes[clave] = {
                            'nombre': opcion['nombre'],
                            'parametros': opcion['parametros'],
                            'tiempos': [],
                            'filas': filas,
                        }
                    mediciones_concurrentes[clave]['tiempos'].append(
                        duracion_ms
                    )

            for datos in mediciones_concurrentes.values():
                cs.guardar_resultado(
                    resultados, 'mongodb', 'concurrente', escenario,
                    cf.USUARIOS_SIMULTANEOS, datos['nombre'],
                    len(datos['tiempos']), datos['tiempos'],
                    datos['filas'], datos['parametros'],
                )

            if tiempos_grupo:
                estadisticas = cs.calcular_estadisticas(tiempos_grupo)
                cs.guardar_resultado(
                    resultados, 'mongodb', 'concurrente', escenario,
                    cf.USUARIOS_SIMULTANEOS, 'RESUMEN_GRUPO',
                    len(tiempos_grupo), tiempos_grupo, 0, None,
                    round(estadisticas['media'], 3),
                )

        return resultados
    finally:
        cliente.close()


def exportar_resultados_mongodb(resultados):
    """
    Exporta las mediciones MongoDB al CSV usado por el analisis.
    """
    columnas = [
        'modelo', 'modalidad', 'escenario', 'usuarios', 'consulta',
        'parametros', 'media_ms', 'mediana_ms', 'desviacion_ms',
        'repeticiones', 'filas', 'tiempo_grupo_ms'
    ]
    ruta_src = os.path.dirname(os.path.abspath(__file__))
    ruta_raiz = os.path.dirname(ruta_src)
    ruta_csv = os.path.join(ruta_raiz, 'consultas', 'resultados_sql.csv')
    resultados_existentes = []
    if os.path.exists(ruta_csv):
        with open(ruta_csv, 'r', newline='', encoding='utf-8') as archivo:
            resultados_existentes = [
                fila for fila in csv.DictReader(archivo)
                if fila.get('modelo') != 'mongodb'
            ]

    with open(ruta_csv, 'w', newline='', encoding='utf-8') as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(resultados_existentes)
        escritor.writerows(resultados)

    log_consultas.info(
        f'[MONGODB] --> Resultados guardados en {ruta_csv}'
    )
    print(f'\n[MONGODB] Resultados guardados en {ruta_csv}', flush=True)




