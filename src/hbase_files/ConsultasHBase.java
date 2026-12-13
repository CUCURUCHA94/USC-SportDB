import java.io.IOException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

import org.apache.hadoop.hbase.TableName;
import org.apache.hadoop.hbase.client.Connection;
import org.apache.hadoop.hbase.client.Result;
import org.apache.hadoop.hbase.client.ResultScanner;
import org.apache.hadoop.hbase.client.Scan;
import org.apache.hadoop.hbase.client.Table;
import org.apache.hadoop.hbase.util.Bytes;

public class ConsultasHBase {

    public static void ocupacionActividades(Connection conexion) throws IOException {

        List<String[]> resultados = new ArrayList<>();
        try ( Table tabla = conexion.getTable( TableName.valueOf("actividad"));

            ResultScanner scanner = tabla.getScanner(new Scan().addColumn(Bytes.toBytes("info"), Bytes.toBytes("nombre")) .addColumn(Bytes.toBytes("info"), Bytes.toBytes("plazas")).addColumn(Bytes.toBytes("estadisticas"), Bytes.toBytes("inscritos")))
        ) {

            for (Result fila : scanner) {
                byte[] nombreBytes = fila.getValue(Bytes.toBytes("info"),Bytes.toBytes("nombre"));
                byte[] plazasBytes = fila.getValue(Bytes.toBytes("info"),Bytes.toBytes("plazas"));
                byte[] inscritosBytes = fila.getValue(Bytes.toBytes("estadisticas"),Bytes.toBytes("inscritos"));

                if (nombreBytes == null || plazasBytes == null) {
                    continue;
                }

                String nombre = Bytes.toString(nombreBytes);
                int plazas = Integer.parseInt(Bytes.toString(plazasBytes));
                int inscritos = inscritosBytes == null ? 0 : Integer.parseInt(Bytes.toString(inscritosBytes));
                int plazasLibres = plazas - inscritos;

                double ocupacion = plazas > 0 ? 100.0 * inscritos / plazas : 0.0;

                resultados.add(new String[] { nombre, String.valueOf(plazas),String.valueOf(inscritos),String.valueOf(plazasLibres),String.format(java.util.Locale.US, "%.2f", ocupacion)});
            }
        }

        // Ordenar por porcentaxe de ocupación descendente
        resultados.sort( Comparator.comparingDouble( (String[] r) -> Double.parseDouble(r[4]) ).reversed());

        System.out.println("\n=== OCUPACIÓN DAS ACTIVIDADES ===");
        System.out.printf( "%-30s %10s %12s %12s %12s%n", "Actividad", "Plazas", "Inscritos", "Libres", "Ocupación %" );

        for (String[] r : resultados) {
            System.out.printf( "%-30s %10s %12s %12s %12s%n", r[0], r[1], r[2], r[3], r[4] );}

        System.out.println( "[HBASE] Actividades consultadas: " + resultados.size() );
    }


    public static void instalacionesMaterial(Connection conexion, int umbral) throws IOException {

        // Acumuladores por instalación
        java.util.Map<String, int[]> resultados = new java.util.HashMap<>();

        byte[] familiaInfo = Bytes.toBytes("instalacion");
        byte[] familiaEstadisticas = Bytes.toBytes("estadisticas");

        Scan scan = new Scan();
        scan.addColumn(familiaInfo, Bytes.toBytes("id"));
        scan.addFamily(familiaEstadisticas);

        try (
            Table tabla = conexion.getTable(TableName.valueOf("actividad"));
            ResultScanner scanner = tabla.getScanner(scan)
        ) {

            for (Result fila : scanner) {

                byte[] idBytes = fila.getValue(
                    familiaInfo,
                    Bytes.toBytes("id")
                );

                if (idBytes == null) continue;

                String idInstalacion = Bytes.toString(idBytes);

                int totalUtilizado = 0;

                // Sumar os materiais utilizados nesta actividade
                java.util.NavigableMap<byte[], byte[]> materiales =
                    fila.getFamilyMap(familiaEstadisticas);

                if (materiales != null) {

                    for (java.util.Map.Entry<byte[], byte[]> entrada
                            : materiales.entrySet()) {

                        String columna = Bytes.toString(entrada.getKey());

                        if (columna.startsWith("material_")) {
                            totalUtilizado += Integer.parseInt(
                                Bytes.toString(entrada.getValue())
                            );
                        }
                    }
                }

                // Equivalente ao HAVING da consulta SQL
                if (totalUtilizado <= umbral) continue;

                // [número de actividades, total de material]
                int[] acumulado = resultados.computeIfAbsent(
                    idInstalacion,
                    k -> new int[2]
                );

                acumulado[0]++;
                acumulado[1] += totalUtilizado;
            }
        }

        System.out.println("\n=== INSTALACIÓNS E MATERIAL ===");

        System.out.printf(
            "%-15s %15s %18s %18s%n",
            "Instalación", "Actividades", "Total material", "Media material"
        );

        for (java.util.Map.Entry<String, int[]> entrada
                : resultados.entrySet()) {

            int[] valores = entrada.getValue();

            double media = (double) valores[1] / valores[0];

            System.out.printf(
                "%-15s %15d %18d %18.2f%n",
                entrada.getKey(),
                valores[0],
                valores[1],
                media
            );
        }
    }

























}
