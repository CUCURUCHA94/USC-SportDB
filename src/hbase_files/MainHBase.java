import org.apache.hadoop.hbase.client.Connection;

public class MainHBase {

    public static void main(String[] args) {

        try {
            Connection conexion = ConexionHBase.conectar();

            if (args.length == 0) {
                System.out.println("Indica 'importar' ou o nome dunha consulta.");
                return;
            }
            long inicio = System.nanoTime();
            switch (args[0]) {

                case "importar":
                    ImportarHBase.importarCampus(conexion, "data/relacional/campus.csv");
                    ImportarHBase.importarInstalaciones(conexion, "data/relacional/instalacion.csv");
                    ImportarHBase.importarUsuarios(conexion, "data/relacional/usuario.csv");
                    ImportarHBase.importarMonitores(conexion, "data/relacional/monitor.csv");
                    ImportarHBase.importarDeportistas(conexion, "data/relacional/deportista.csv");
                    ImportarHBase.importarDisciplinas(conexion, "data/relacional/disciplina.csv");
                    ImportarHBase.importarActividades(conexion, "data/relacional/actividad.csv");
                    ImportarHBase.importarMateriales(conexion, "data/relacional/material.csv");
                    ImportarHBase.importarInscripciones(conexion, "data/relacional/inscripcion.csv");
                    ImportarHBase.importarUtiliza(conexion, "data/relacional/utiliza.csv");
                    ImportarHBase.calcularInscritos(conexion);
                    System.out.println("[HBASE] Importación completada.");
                    break;

                case "ocupacion_actividades":
                    ConsultasHBase.ocupacionActividades(conexion);
                    break;

                case "instalaciones_material":
                    ConsultasHBase.instalacionesMaterial(conexion, 10);
                    break;

                case "disciplina_descendiente":
                    ConsultasHBase.disciplinaDescendiente(conexion, "1");
                    break;

                case "disciplina_ascendente":
                    ConsultasHBase.disciplinaAscendente(conexion, "1");
                    break;

                case "actividades_descripcion":
                    ConsultasHBase.actividadesDescripcion(conexion, "neuromuscular", 50);
                    break;

                case "material_descripcion":
                    ConsultasHBase.materialDescripcion(conexion, "telemetría");
                    break;

                case "usuarios_campus":
                    ConsultasHBase.usuariosCampus(conexion, 1000);
                    break;

                case "actividades_cercanas":
                    ConsultasHBase.actividadesCercanas(conexion, 500, "5");
                    break;

                default:
                    throw new IllegalArgumentException(
                        "Consulta descoñecida: " + args[0]
                    );
            }

            if (!args[0].equals("importar")) {
                long fin = System.nanoTime();
                double tiempoMs = (fin - inicio) / 1_000_000.0;
                System.out.printf( java.util.Locale.US, "HBASE_TIEMPO_MS=%.3f%n", tiempoMs
                );
            }

        } catch (Exception e) {
            System.err.println("[HBASE] Error:");
            e.printStackTrace();
            System.exit(1);

        } finally {
            try {
                ConexionHBase.cerrar();
            } catch (Exception e) {
                e.printStackTrace();
            }
        }
    }
}
