## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
import os
import csv
import random
from datetime import datetime, timedelta

## -- ## -- ## -- ## --| DATOS BASE |-- ## -- ## -- ## -- ##
NOMBRES = [
    'Alejandro', 'Daniel', 'Pablo', 'David', 'Adrián', 'Álvaro', 'Javier', 'Carlos', 'Sergio', 'Jorge',
    'Hugo', 'Mateo', 'Mario', 'Diego', 'Manuel', 'Miguel', 'Antonio', 'José', 'Juan', 'Francisco',
    'Andrés', 'Guillermo', 'Marcos', 'Iker', 'Lucas', 'Nicolás', 'Martín', 'Leo', 'Víctor', 'Raúl',
    'Lucía', 'María', 'Paula', 'Sara', 'Carla', 'Marta', 'Julia', 'Alba', 'Daniela', 'Sofía',
    'Ana', 'Elena', 'Laura', 'Carmen', 'Valeria', 'Noa', 'Rosa', 'Isabel', 'Raquel', 'Patricia',
    'Teresa', 'Claudia', 'Irene', 'Andrea', 'Natalia', 'Marina', 'Cristina', 'Silvia', 'Eva', 'Beatriz'
]
APELLIDOS = [
    'García', 'Fernández', 'González', 'Rodríguez', 'López', 'Martínez', 'Sánchez', 'Pérez', 'Gómez', 'Martín',
    'Jiménez', 'Ruiz', 'Hernández', 'Díaz', 'Moreno', 'Muñoz', 'Álvarez', 'Romero', 'Alonso', 'Gutiérrez',
    'Navarro', 'Torres', 'Domínguez', 'Vázquez', 'Ramos', 'Gil', 'Ramírez', 'Serrano', 'Blanco', 'Molina',
    'Morales', 'Suárez', 'Ortega', 'Delgado', 'Castro', 'Ortiz', 'Rubio', 'Marín', 'Sanz', 'Núñez',
    'Iglesias', 'Medina', 'Garrido', 'Cortés', 'Castillo', 'Santos', 'Lozano', 'Guerrero', 'Cano', 'Prieto'
]
CALLES = [
    'Ronda da Muralla', 'Rúa do Franco', 'Rúa Nova', 'Rúa do Vilar', 'Rúa da Raíña',
    'Rúa do Príncipe', 'Rúa de Urzáiz', 'Rúa Rosalía de Castro', 'Avenida de Samil',
    'Rúa Real', 'Ronda de Outeiro', 'Avenida de Arteixo', 'Cantón Grande',
    'Rúa da Oliva', 'Rúa Benito Corbal', 'Rúa do Paseo', 'Avenida da Habana',
    'Rúa de San Pedro', 'Avenida de Castelao', 'Rúa de San Andrés', 'Avenida das Américas',
    'Rúa do Progreso', 'Rúa Camiño Francés', 'Avenida de Fisterra', 'Rúa das Orfas',
    'Praza de María Pita', 'Praza do Obradoiro', 'Rúa Policarpo Sanz', 'Avenida de Buenos Aires',
    'Rúa Nova de Abaixo', 'Rúa Concepción Arenal', 'Rúa Xeneral Pardiñas', 'Avenida de Camelias'
]
DISCIPLINAS = [
    # Nivel 1 (Raíz)
    (1, 'Deportes de Equipo', 'Sistemas dinámicos de alta intensidad. Exige sinergia táctica, comunicación no verbal inmediata y sincronización de patrones biomecánicos para lograr superioridad.', None),
    (2, 'Deportes Individuales', 'Rendimiento biomecánico y consumo máximo de oxígeno en un solo sujeto. La autorregulación fisiológica y la economía de esfuerzo son cruciales para el éxito.', None),
    (3, 'Deportes de Raqueta', 'Disciplinas acíclicas con sprints y coordinación óculo-manual extrema. Exigen propiocepción reactiva y alta tolerancia a la fatiga del sistema nervioso central.', None),
    (11, 'Deportes de Combate', 'Enfrentamiento cuerpo a cuerpo. Predomina el sistema anaeróbico láctico, exigiendo gestión del estrés fisiológico y anticipación de patrones motores bajo presión.', None),
    (17, 'Deportes de Fuerza', 'Movilización de cargas externas máximas. Reclutamiento total de unidades motoras de contracción rápida, alta tensión mecánica y adaptación del sistema nervioso.', None),

    # Nivel 2
    (4, 'Deportes de Balón', 'Control cinemático de un móvil. Exige agilidad reactiva, fuerza explosiva en espacios reducidos y toma de decisiones bajo severa presión metabólica y psicológica.', 1),
    (7, 'Natación', 'Desplazamiento hidrodinámico en medio denso. Desarrolla hipertrofia concéntrica, eficiencia respiratoria restrictiva y técnica milimétrica para reducir resistencia.', 2),
    (8, 'Atletismo', 'Evaluación de capacidades condicionales, desde velocidad al fondo. Combina alta eficiencia de sistemas energéticos con la expresión técnica del patrón de marcha.', 2),
    (9, 'Tenis', 'Ratios esfuerzo-pausa variables. Usa la activación secuencial de la cadena cinética para generar torque, exigiendo gran resistencia neuromuscular periférica.', 3),
    (10, 'Pádel', 'Actividad acíclica de distancias cortas. Exige reflejos rápidos para resolver trayectorias rebotadas, predominio anaeróbico aláctico y fuerte impacto articular.', 3),
    (13, 'Boxeo', 'Acciones de percusión continua. Exige resistencia a la fatiga neuromuscular, alta explosividad en el tren superior, reflejos periféricos y movilidad de piernas.', 11),
    (15, 'Ciclismo', 'Actividad cíclica en cadena cerrada. Exige alta eficiencia mitocondrial, elevación del umbral de lactato y aerodinámica para mantener una gran producción de vatios.', 2),
    (16, 'Gimnasia Artística', 'Ejecución acrobática compleja. Exige flexibilidad extrema, control preciso del centro de masa y niveles de fuerza relativa superiores a cualquier otra disciplina.', 2),
    (18, 'Halterofilia', 'Movimientos balísticos de alta complejidad. Máxima expresión de potencia (fuerza x velocidad). Requiere coordinación intermuscular y gran movilidad articular activa.', 17),
    (23, 'Artes Marciales de Agarre', 'Combate enfocado en proyecciones y sumisiones. Combina control posicional y manipulación articular, exigiendo extrema resistencia muscular isocinética y base de apoyo.', 11),

    # Nivel 3
    (5, 'Fútbol', 'Deporte intermitente de metabolismo mixto. Alterna fases aeróbicas y anaeróbicas alácticas. Exige tolerancia al daño muscular por contracciones excéntricas.', 4),
    (6, 'Baloncesto', 'Esfuerzos intermitentes de máxima intensidad. Requiere capacidad glucolítica, potencia pliométrica continua para saltos verticales y precisión neuromotora bajo fatiga.', 4),
    (14, 'Voleibol', 'Deporte de red intermitente. Exige altísima capacidad pliométrica para saltos verticales, tiempo de vuelo maximizado y anticipación visual ante trayectorias rápidas.', 4),
    (12, 'Judo', 'Uso biomecánico de palancas para alterar el centro de gravedad. Demanda fuerza isométrica, propiocepción dinámica y fuerza explosiva desde posiciones de desventaja.', 23),
    (21, 'Carreras de Velocidad', 'Pruebas de atletismo cortas. Dependencia absoluta del metabolismo anaeróbico aláctico y del reclutamiento sincrónico de fibras rápidas tipo IIb en un tiempo mínimo.', 8),

    # Nivel 4
    (19, 'Fútbol Sala', 'Versión compacta de gran intensidad. Multiplica la frecuencia de transiciones, exigiendo un sistema de fosfágenos hiperactivo y decisiones instantáneas en poco espacio.', 5),
    (20, 'Fútbol Playa', 'Juego en arena que anula el ciclo estiramiento-acortamiento. Provoca extremo desgaste de la musculatura estabilizadora inferior y exige alto nivel de control aéreo.', 5),
    (22, '100 Metros Lisos', 'Máxima aceleración humana. Requiere tiempo de contacto mínimo con el suelo, perfecta biomecánica de zancada y extrema resistencia a la pérdida de velocidad al final.', 21),
    (24, 'Judo Deportivo', 'Versión competitiva que penaliza la inactividad y premia proyecciones de amplitud. Exige una gestión táctica del agarre (Kumikata) de altísima exigencia física.', 12)
]
MATERIALES = [
    'Balón', 'Raqueta', 'Colchoneta', 'Pesas', 'Cinta', 'Red', 'Cronómetro', 'Silbato',
    'Barra Olímpica', 'Discos Bumper', 'Mancuernas Hexagonales', 'Kettlebell', 
    'Bandas de Resistencia', 'TRX (Sistema de Suspensión)', 'Cajón Pliométrico', 
    'Fitball', 'Foam Roller (Rodillo de Espuma)', 'Vallas de Agilidad', 'Conos de Señalización',
    'Chaleco Lastrado', 'Pulsómetro', 'Cuerda de Salto', 'Bosu', 'Medidor de Lactato'
]
TIPOS_INSTALACION = [
    'Pabellón', 'Gimnasio', 'Piscina Olímpica', 'Pista de Atletismo', 'Cancha', 'Sala Polivalente',
    'Tatami de Artes Marciales', 'Campo de Césped Artificial', 'Campo de Césped Natural',
    'Pista de Pádel', 'Pista de Tenis de Tierra Batida', 'Sala de Ciclo Indoor', 
    'Zona de Halterofilia (Drop Zone)', 'Rocódromo', 'Piscina de Rehabilitación', 
    'Pista Polideportiva Exterior', 'Pista de Vóley Playa'
]
DESC_ACTIVIDADES = [
    'Sesión orientada al desarrollo de hipertrofia miofibrilar.',
    'Entrenamiento HIIT para adaptación metabólica.',
    'Protocolo de recuperación activa y movilidad articular.',
    'Ciclo de trabajo de resistencia aeróbica extensiva.',
    'Simulación táctica con estrés condicional.',
    'Trabajo de fuerza máxima con foco en el reclutamiento de unidades motoras.',
    'Sesión de pliometría enfocada en la optimización del ciclo estiramiento-acortamiento.',
    'Desarrollo de la potencia aeróbica máxima (PAM) mediante series fraccionadas cortas.',
    'Entrenamiento técnico-táctico en espacios reducidos para agilizar la toma de decisiones.',
    'Acondicionamiento neuromuscular específico enfocado en la prevención de lesiones articulares.',
    'Trabajo de propiocepción y estabilidad del core en superficies inestables.',
    'Sesión de resistencia anaeróbica láctica con alta acumulación de metabolitos.',
    'Desarrollo de la fuerza explosiva y velocidad de reacción ante estímulos visuales y auditivos.',
    'Evaluación condicional mediante test de 1RM y control de velocidad de ejecución (VBT).',
    'Sesión de flexibilidad activa e inhibición autogénica para la mejora del rango de movimiento (ROM).'
]
DESC_MATERIALES = [
    'Equipamiento homologado por federación con desgaste medio.',
    'Implemento diseñado para minimizar el riesgo de lesión.',
    'Dispositivo para sobrecarga y adaptación neuromuscular.',
    'Material auxiliar para monitorización de cargas.',
    'Material de última generación calibrado específicamente para competiciones oficiales.',
    'Dispositivo de telemetría deportiva para el control de variables cinemáticas en tiempo real.',
    'Equipamiento de base inestable para trabajo propioceptivo y activación de la musculatura estabilizadora.',
    'Superficie de absorción de impactos diseñada para reducir la carga mecánica articular.',
    'Implemento de carga elástica progresiva para picos de tensión isométrica en fases finales del movimiento.',
    'Accesorio biomecánico para la restricción o facilitación específica de rangos de movimiento (ROM).',
    'Elemento de fricción modificada para optimizar el agarre manual y la transferencia de fuerzas.',
    'Equipamiento pesado destinado a la estimulación mecánica del sistema óseo y tendinoso.'
]

# Factor de crecimiento del conjunto de datos
FACTOR_ESCALA = 5

# Volúmenes originales
NUM_INSTALACIONES = 50
NUM_USUARIOS = 10000
NUM_MONITORES = 2000
NUM_ACTIVIDADES = 20000
NUM_MATERIALES = 2000


def crear_poligono(campus):
    min_lon, min_lat, max_lon, max_lat = campus[3:]
    return (f'SRID=4326;POLYGON(('
        f'{min_lon} {min_lat}, '
        f'{max_lon} {min_lat}, '
        f'{max_lon} {max_lat}, '
        f'{min_lon} {max_lat}, '
        f'{min_lon} {min_lat}'
        f'))')

def crear_superficie(lon, lat):
    ancho = random.uniform(0.0003, 0.0008)
    alto = random.uniform(0.0002, 0.0005)
    return (
        f'SRID=4326;POLYGON(('
        f'{lon-ancho} {lat-alto}, '
        f'{lon+ancho} {lat-alto}, '
        f'{lon+ancho} {lat+alto}, '
        f'{lon-ancho} {lat+alto}, '
        f'{lon-ancho} {lat-alto}'
        f'))'
    )
## -- ## -- ## -- ## --| GENERACION MASIVA |-- ## -- ## -- ## -- ##


def main():
    #1. Generar 5 Campus
    campuses = [
        [1, 'Campus Santiago Norte', 'Santiago', -8.5500, 42.8850, -8.5400, 42.8950],
        [2, 'Campus Santiago Sur', 'Santiago', -8.5650, 42.8700, -8.5530, 42.8800],
        [3, 'Campus Lugo', 'Lugo', -7.5650, 43.0040, -7.5480, 43.0160],
        [4, 'Campus Vigo', 'Vigo', -8.7000, 42.1600, -8.6750, 42.1800],
        [5, 'Campus Coruña', 'Coruña', -8.4200, 43.3250, -8.4000, 43.3400]
    ]

    #2. Generar 50 Instalaciones
    instalaciones = []

    for i in range(1, NUM_INSTALACIONES * FACTOR_ESCALA + 1):
        id_campus = random.randint(1, len(campuses))
        campus = campuses[id_campus - 1]

        lon = random.uniform(campus[3], campus[5])
        lat = random.uniform(campus[4], campus[6])

        instalaciones.append([
            i,
            f'{random.choice(TIPOS_INSTALACION)} {i}',
            random.randint(50, 1000),
            id_campus,
            f'Sector {chr(65 + (i % 26))}',
            None,
            crear_superficie(lon, lat)
        ])

    #3. Generar 10.000 Usuarios (2.000 Monitores, 8.000 Deportistas)
    usuarios, monitores, deportistas = [], [], []

    total_usuarios = NUM_USUARIOS * FACTOR_ESCALA
    total_monitores = NUM_MONITORES * FACTOR_ESCALA

    for i in range(1, total_usuarios + 1):
        id_campus = random.randint(1, len(campuses))
        campus = campuses[id_campus - 1]

        centro_lon = (campus[3] + campus[5]) / 2
        centro_lat = (campus[4] + campus[6]) / 2

        lon = centro_lon + random.uniform(-0.015, 0.015)
        lat = centro_lat + random.uniform(-0.015, 0.015)

        usuarios.append([
            i,
            random.choice(NOMBRES),
            f'{random.choice(APELLIDOS)} {random.choice(APELLIDOS)}',
            f'user{i}@gmail.com',
            random.choice(CALLES),
            str(random.randint(1, 200)),
            f"{random.randint(1, 15)} {random.choice(['A','B','C'])}",
            id_campus,
            f'SRID=4326;POINT({lon} {lat})'
        ])

        if i <= total_monitores:
            monitores.append([
                i,
                random.choice(DISCIPLINAS)[1],
                random.choice(['Grado CAFyD', 'TAFAD', 'TSEAS'])
            ])
        else:
            deportistas.append([
                i,
                random.choices([True, False], weights=[20, 80])[0]
            ])

    #4. Disciplinas
    disciplinas = [[d[0], d[1], d[2], d[3]] for d in DISCIPLINAS]

    #5. Generar 20.000 Actividades
    actividades = []

    for i in range(1, NUM_ACTIVIDADES * FACTOR_ESCALA + 1):
        ini = datetime(2026, 1, 1) + timedelta(
            days=random.randint(0, 300),
            hours=random.randint(8, 20)
        )

        actividades.append([
            i,
            f'Sesión numero {i}',
            random.choice(DESC_ACTIVIDADES),
            ini.strftime('%Y-%m-%d %H:%M:%S'),
            (ini + timedelta(hours=random.choice([1, 2]))).strftime('%Y-%m-%d %H:%M:%S'),
            random.randint(20, 100),
            random.randint(1, len(instalaciones)),
            random.randint(1, len(disciplinas)),
            random.randint(1, len(monitores))
        ])

    #6. Generar 2.000 Materiales
    materiales = []

    for i in range(1, NUM_MATERIALES * FACTOR_ESCALA + 1):
        total = random.randint(10, 100)

        materiales.append([
            i,
            random.randint(1, len(instalaciones)),
            f'{random.choice(MATERIALES)} {i}',
            random.choice(DESC_MATERIALES),
            total,
            random.randint(0, total)
        ])

    #7 y 8. Generar Utiliza e Inscripciones ultra-rápidas
    utiliza, inscripciones = [], []

    for act in actividades:
        # Materiales usados por actividad
        id_act, plazas = act[0], act[5]

        # Materiales utilizados por actividad
        mat_elegidos = random.sample(
            materiales,
            k=random.randint(1, 3)
        )

        for m in mat_elegidos:
            utiliza.append([
                id_act,
                m[0],
                random.randint(1, 5)
            ])

        # Inscripciones de deportistas
        num_inscritos = random.randint(5, plazas)

        deps_elegidos = random.sample(
            deportistas,
            k=num_inscritos
        )

        fecha_insc = (
            datetime.strptime(act[3], '%Y-%m-%d %H:%M:%S')
            - timedelta(days=random.randint(1, 10))
        ).strftime('%Y-%m-%d %H:%M:%S')

        for d in deps_elegidos:
            inscripciones.append([
                id_act,
                d[0],
                fecha_insc
            ])

    #----| Exportación a carpetas
    exportaciones = {
        'campus.csv': (['id_campus', 'nombre', 'localizacion', 'ubicacion'],[[*c[:3], crear_poligono(c)] for c in campuses]),
        'instalacion.csv': (['id_instalacion', 'nombre', 'capacidad', 'id_campus', 'localizacion', 'superficie', 'ubicacion'], instalaciones),
        'usuario.csv': (['id_usuario', 'nombre', 'apellidos', 'correo', 'dir_calle', 'dir_numero', 'dir_piso', 'id_campus', 'ubicacion'], usuarios),
        'monitor.csv': (['id_usuario', 'especialidad', 'titulacion'], monitores),
        'deportista.csv': (['id_usuario', 'elite'], deportistas),
        'disciplina.csv': (['id_disciplina', 'nombre', 'descripcion', 'disciplina_padre'], disciplinas),
        'actividad.csv': (['id_actividad', 'nombre', 'descripcion', 'fecha_ini', 'fecha_fin', 'plazas', 'id_instalacion', 'id_disciplina', 'id_monitor'], actividades),
        'material.csv': (['id_material', 'id_instalacion', 'nombre', 'descripcion', 'cantidad_total', 'cantidad_disponible'], materiales),
        'utiliza.csv': (['id_actividad', 'id_material', 'cantidad_utilizada'], utiliza),
        'inscripcion.csv': (['id_actividad', 'id_deportista', 'fecha_inscripcion'], inscripciones)
    }

    carpeta = './data/relacional'
    os.makedirs(carpeta, exist_ok=True)
    for nombre, (headers, filas) in exportaciones.items():
        ruta_archivo = os.path.join(carpeta, nombre)
        with open(ruta_archivo, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows([[e if e is not None else '' for e in fila] for fila in filas])

if __name__ == '__main__':
    main()
