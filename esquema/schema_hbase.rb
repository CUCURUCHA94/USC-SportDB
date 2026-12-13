create 'campus', 'info' unless exists('campus')

create 'instalacion', 'info', 'campus' unless exists('instalacion')

create 'usuario', 'info', 'campus', 'tipo' unless exists('usuario')

create 'disciplina', 'info', 'jerarquia' unless exists('disciplina')

create 'actividad', 'info', 'disciplina', 'instalacion', 'monitor', 'estadisticas' unless exists('actividad')

create 'material', 'info', 'stock', 'instalacion' unless exists('material')

create 'inscripcion', 'info', 'deportista', 'actividad' unless exists('inscripcion')
