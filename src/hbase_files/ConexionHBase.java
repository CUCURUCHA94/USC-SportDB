import java.io.IOException;

import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.hbase.HBaseConfiguration;
import org.apache.hadoop.hbase.client.Connection;
import org.apache.hadoop.hbase.client.ConnectionFactory;

public class ConexionHBase {

    private static Connection conexion;

    public static Connection conectar() throws IOException {

        if (conexion == null || conexion.isClosed()) {

            Configuration config = HBaseConfiguration.create();

            config.set("hbase.zookeeper.quorum", "localhost");
            config.set("hbase.zookeeper.property.clientPort", "2181");

            conexion = ConnectionFactory.createConnection(config);

            System.out.println("[HBASE] Conexion establecida correctamente.");
        }

        return conexion;
    }

    public static void cerrar() throws IOException {

        if (conexion != null && !conexion.isClosed()) {
            conexion.close();

            System.out.println("[HBASE] Conexion cerrada.");
        }
    }
}
