## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
from logs import log_consultas
import config as cf
from motor.motor_asyncio import AsyncIOMotorClient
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

async def consultas_mongodb():
    """
    Ejecuta y mide las consultas MongoDB configuradas.
    """
    cliente = AsyncIOMotorClient(
        cf.MONGO_URI,
        serverSelectionTimeoutMS=cf.MONGO_SERVER_SELECTION_TIMEOUT_MS,
    )

    try:
        db = cliente[cf.MONGO_DATABASE]
        await db.command('ping')
        mediciones = {}

        for nombre, (coleccion, pipeline) in MONGODB_PIPELINES.items():
            inicio = time.perf_counter()
            cursor = db[coleccion].aggregate(pipeline)
            documentos = await cursor.to_list(length=None)
            duracion_ms = (time.perf_counter() - inicio) * 1000
            mediciones[nombre] = {
                'duracion_ms': duracion_ms,
                'filas': len(documentos),
            }
            print(
                f'[MONGODB] {nombre}: {duracion_ms:.3f} ms, '
                f'{len(documentos)} filas'
            )
            log_consultas.info(
                f'[MONGODB] --> {nombre}: {duracion_ms:.3f} ms, '
                f'{len(documentos)} filas'
            )

        return mediciones
    finally:
        cliente.close()




