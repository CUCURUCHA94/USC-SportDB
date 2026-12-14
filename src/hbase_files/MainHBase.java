import org.apache.hadoop.hbase.client.Connection;

public class MainHBase {

    public static void main(String[] args) {

        try {
            Connection conexion = ConexionHBase.conectar();

            ImportarHBase.importarCampus(       conexion, "data/relacional/campus.csv"     );
            ImportarHBase.importarInstalaciones(conexion, "data/relacional/instalacion.csv");
            ImportarHBase.importarUsuarios(     conexion, "data/relacional/usuario.csv"    );
            ImportarHBase.importarMonitores(    conexion, "data/relacional/monitor.csv"    );
            ImportarHBase.importarDeportistas(  conexion, "data/relacional/deportista.csv" );
            ImportarHBase.importarDisciplinas(  conexion, "data/relacional/disciplina.csv" );
            ImportarHBase.importarActividades(  conexion, "data/relacional/actividad.csv"  );
            ImportarHBase.importarMateriales(   conexion, "data/relacional/material.csv"   );
            ImportarHBase.importarInscripciones(conexion, "data/relacional/inscripcion.csv");
            ImportarHBase.importarUtiliza(      conexion, "data/relacional/utiliza.csv"    );

            ImportarHBase.calcularInscritos(conexion);


            ConsultasHBase.ocupacionActividades(conexion);
            ConsultasHBase.instalacionesMaterial(conexion, 10);

            System.out.println("[HBASE] Importación completada.");

        } catch (Exception e) {
            System.err.println("[HBASE] Error:");
            e.printStackTrace();

        } finally {
            try {
                ConexionHBase.cerrar();
            } catch (Exception e) {
                e.printStackTrace();
            }
        }
    }
}
