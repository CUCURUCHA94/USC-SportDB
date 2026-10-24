## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
import os
import csv
import random
from datetime import datetime, timedelta

## -- ## -- ## -- ## --| DATOS BASE |-- ## -- ## -- ## -- ##
NOMBRES = ['Laura', 'Carlos', 'Marta', 'David', 'Lucía', 'Jorge', 'Ana', 'José', 'Sofía', 'Pablo', 'Elena', 'Diego']
APELLIDOS = ['García', 'Fernández', 'González', 'Rodríguez', 'López', 'Martínez', 'Sánchez', 'Pérez', 'Gómez', 'Martín']
CALLES = ['Gran Vía', 'Calle Mayor', 'Avenida de América', 'Paseo del Prado', 'Calle Alcalá', 'Ronda de Atocha']
DISCIPLINAS = [
    (1, 'Deportes de Equipo', 'Sistemas dinámicos complejos con interacciones intermitentes de alta intensidad. Requiere sinergia táctica, toma de decisiones bajo estrés y perfiles fisiológicos híbridos (aeróbico-anaeróbico).', None),
    (2, 'Deportes Individuales', 'Actividades de ciclo cerrado o abierto donde el rendimiento biomecánico y la eficiencia del consumo máximo de oxígeno (VO2 máx) o la potencia aláctica recaen en un solo sujeto.', None),
    (3, 'Deportes de Raqueta', 'Disciplinas acíclicas caracterizadas por sprints cortos, frenadas excéntricas, cambios de dirección (COD) y coordinación óculo-manual de alta frecuencia temporal.', None),
    (4, 'Deportes de Balón', 'Subcategoría de equipo centrada en el control cinemático de un móvil. Exige desarrollo de la propiocepción, agilidad reactiva y aplicación de fuerza explosiva en tren inferior y superior.', 1),
    (5, 'Fútbol', 'Deporte intermitente. Demanda un metabolismo mixto con predominancia aeróbica para la recuperación, intercalado con acciones anaeróbicas alácticas (sprints, saltos, golpeos) y tolerancia a la acumulación de lactato.', 4),
    (6, 'Baloncesto', 'Disciplina caracterizada por esfuerzos intermitentes de máxima intensidad. Requiere alta capacidad glucolítica, potencia pliométrica para el salto vertical y resistencia a la fatiga neuromuscular.', 4),
    (7, 'Natación', 'Desplazamiento hidrodinámico que minimiza el drag (resistencia al avance). Desarrolla hipertrofia concéntrica del tren superior, eficiencia cardiorrespiratoria y adaptación a la hipoxia moderada.', 2),
    (8, 'Atletismo', 'Evaluación pura de las capacidades condicionales. Abarca desde la expresión máxima de la vía de los fosfágenos (velocidad) hasta la optimización de la beta-oxidación de grasas (fondo).', 2),
    (9, 'Tenis', 'Deporte intermitente de ratios esfuerzo-pausa variables (ej. 1:3). Depende de la cadena cinética para generar torque en el golpeo y resistencia aeróbica para mantener la velocidad de desplazamiento lateral.', 3),
    (10, 'Pádel', 'Actividad acíclica con alta densidad de impactos. Exige reflejos rápidos, resistencia a la fatiga periférica en miembros superiores y agilidad para resolver trayectorias parabólicas impredecibles.', 3)
]
MATERIALES = ['Balón', 'Raqueta', 'Colchoneta', 'Pesas', 'Cinta', 'Red', 'Cronómetro', 'Silbato']
TIPOS_INSTALACION = ['Pabellón', 'Gimnasio', 'Piscina', 'Pista de Atletismo', 'Cancha', 'Sala Polivalente']
DESC_ACTIVIDADES = [
    'Sesión orientada al desarrollo de hipertrofia miofibrilar y fuerza máxima.',
    'Entrenamiento HIIT (High-Intensity Interval Training) para adaptación metabólica.',
    'Protocolo de recuperación activa, liberación miofascial y movilidad articular.',
    'Ciclo de trabajo de resistencia aeróbica extensiva (Zonas 1-2).',
    'Simulación táctica con estrés condicional y trabajo de agilidad reactiva.'
]
DESC_MATERIALES = [
    'Equipamiento homologado por federación internacional con desgaste medio.',
    'Implemento diseñado para minimizar el riesgo de lesión por estrés repetitivo.',
    'Dispositivo para sobrecarga progresiva y adaptación neuromuscular.',
    'Material auxiliar para monitorización y control de cargas mecánicas.'
]


## -- ## -- ## -- ## --| GENERACION DE DATOS |-- ## -- ## -- ## -- ##
def main():

    #----| 1. Generar Campus
    campuses = [
        [1, 'Campus Santiago Norte', 'Santiago'],
        [2, 'Campus Santiago Sur', 'Santiago'],
        [3, 'Campus Lugo', 'Lugo']
    ]

    #----| 2. Generar Instalaciones
    instalaciones = []
    for i in range(1, 16):
        capacidad = random.randint(20, 500)
        superficie = round(random.uniform(100.0, 5000.0), 2)
        id_campus = random.randint(1, len(campuses))
        tipo = random.choice(TIPOS_INSTALACION)
        instalaciones.append([i, f'{tipo} {chr(64+i)}', capacidad, id_campus, f'Sector {chr(64+i)}', superficie])

    #----| 3. Generar Usuarios (Monitores y Deportistas)
    usuarios, monitores, deportistas = [], [], []
    
    for i in range(1, 101):
        nombre = random.choice(NOMBRES)
        apellido1 = random.choice(APELLIDOS)
        apellido2 = random.choice(APELLIDOS)
        correo = f'{nombre.lower()}.{apellido1.lower()}{i}@gmail.com'
        calle = random.choice(CALLES)
        numero = str(random.randint(1, 150))
        piso = f"{random.randint(1, 10)} {random.choice(['A','B','C'])}"
        id_campus = random.randint(1, len(campuses))
        
        #Añadimos todo a usuarios
        usuarios.append([i, nombre, f'{apellido1} {apellido2}', correo, calle, numero, piso, id_campus])
        #Luego añadimos monitores y deportistas
        if i <= 20: monitores.append([i, random.choice(DISCIPLINAS)[1], random.choice(['Grado CAFyD', 'TAFAD', 'TSEAS'])])
        else: deportistas.append([i, random.choice([False, False, True, False, False])]) #20% de elite

    #----| 4. Generar Disciplinas
    disciplinas = []
    for d_id, nombre, desc, padre in DISCIPLINAS:
        disciplinas.append([d_id, nombre, desc, padre])

    #----| 5. Generar Actividades
    actividades = []
    for i in range(1, 51):
        ini = datetime(2026, 10, 1) + timedelta(days=random.randint(0, 60), hours=random.randint(8, 20))
        fin = ini + timedelta(hours=random.choice([1, 1.5, 2]))
        plazas = random.randint(10, 50)
        desc_act = random.choice(DESC_ACTIVIDADES)
        actividades.append([
            i, f'Sesión {i}', desc_act, 
            ini.strftime('%Y-%m-%d %H:%M:%S'), fin.strftime('%Y-%m-%d %H:%M:%S'), 
            plazas, random.randint(1, len(instalaciones)), 
            random.randint(1, len(disciplinas)), random.randint(1, 20)
        ])

    #----| 6. Generar Materiales
    materiales = []
    for i in range(1, 41):
        total = random.randint(5, 50)
        desc_mat = random.choice(DESC_MATERIALES)
        materiales.append([
            i, random.randint(1, len(instalaciones)), 
            f'{random.choice(MATERIALES)} {i}', desc_mat, 
            total, random.randint(0, total)
        ])

    #----| 7. Generar Utiliza
    utiliza, utiliza_set = [], set()
    for act in actividades:
        m_inst = [m for m in materiales if m[1] == act[6]]
        m_elegidos = random.sample(m_inst, k=min(random.randint(1, 3), len(m_inst))) or random.sample(materiales, k=random.randint(1, 3))
        for m in m_elegidos:
            if (act[0], m[0]) not in utiliza_set:
                utiliza.append([act[0], m[0], random.randint(1, 5)])
                utiliza_set.add((act[0], m[0]))

    #----| 8. Generar Inscripciones
    inscripciones, inscripcion_set = [], set()
    for act in actividades:
        num_inscritos = random.randint(1, act[5])
        d_elegidos = random.sample(deportistas, k=min(num_inscritos, len(deportistas)))
        for d in d_elegidos:
            if (act[0], d[0]) not in inscripcion_set:
                act_ini = datetime.strptime(act[3], '%Y-%m-%d %H:%M:%S')
                fecha_insc = act_ini - timedelta(days=random.randint(1, 15), hours=random.randint(0, 23))
                inscripciones.append([act[0], d[0], fecha_insc.strftime('%Y-%m-%d %H:%M:%S')])
                inscripcion_set.add((act[0], d[0]))

    #----| Exportación
    exportaciones = {
        'campus.csv': (['id_campus', 'nombre', 'localizacion'], campuses),
        'instalacion.csv': (['id_instalacion', 'nombre', 'capacidad', 'id_campus', 'localizacion', 'superficie'], instalaciones),
        'usuario.csv': (['id_usuario', 'nombre', 'apellidos', 'correo', 'dir_calle', 'dir_numero', 'dir_piso', 'id_campus'], usuarios),
        'monitor.csv': (['id_usuario', 'especialidad', 'titulacion'], monitores),
        'deportista.csv': (['id_usuario', 'elite'], deportistas),
        'disciplina.csv': (['id_disciplina', 'nombre', 'descripcion', 'disciplina_padre'], disciplinas),
        'actividad.csv': (['id_actividad', 'nombre', 'descripcion', 'fecha_ini', 'fecha_fin', 'plazas', 'id_instalacion', 'id_disciplina', 'id_monitor'], actividades),
        'material.csv': (['id_material', 'id_instalacion', 'nombre', 'descripcion', 'cantidad_total', 'cantidad_disponible'], materiales),
        'utiliza.csv': (['id_actividad', 'id_material', 'cantidad_utilizada'], utiliza),
        'inscripcion.csv': (['id_actividad', 'id_deportista', 'fecha_inscripcion'], inscripciones)
    }

    carpeta_salida = './relacional'
    os.makedirs(carpeta_salida, exist_ok=True)
    for nombre, (headers, filas) in exportaciones.items():
        ruta_archivo = os.path.join(carpeta_salida, nombre)
        with open(ruta_archivo, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            filas_limpias = [[elem if elem is not None else '' for elem in fila] for fila in filas]
            writer.writerows(filas_limpias) 

if __name__ == '__main__':
    main()