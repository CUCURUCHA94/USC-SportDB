import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;

import org.apache.hadoop.hbase.TableName;
import org.apache.hadoop.hbase.client.Connection;
import org.apache.hadoop.hbase.client.Put;
import org.apache.hadoop.hbase.client.Table;
import org.apache.hadoop.hbase.util.Bytes;

public class ImportarHBase {

    public static void importarCampus(Connection conexion, String rutaCSV) throws IOException {
        try (
            BufferedReader lector = new BufferedReader( new FileReader(rutaCSV) );
            Table tabla = conexion.getTable( TableName.valueOf("campus") );
        ) {

            // Saltamos a cabeceira
            lector.readLine();

            String linea;
            int contador = 0;

            while ((linea = lector.readLine()) != null) {

                if (linea.isBlank()) {
                    continue;
                }

                // O CSV ten catro columnas.
                // A última contén un POLYGON entre comiñas.
                String[] datos = linea.split(",", 4);

                if (datos.length != 4) {
                    throw new IOException( "Fila CSV incorrecta: " + linea);
                }

                String id = datos[0].trim();
                String nombre = datos[1].trim();
                String localizacion = datos[2].trim();

                String ubicacion = datos[3].trim();

                // Eliminamos as comiñas exteriores
                if (ubicacion.startsWith("\"") && ubicacion.endsWith("\"")) {
                    ubicacion = ubicacion.substring(1, ubicacion.length() - 1);
                }

                Put put = new Put(Bytes.toBytes(id));

                put.addColumn(Bytes.toBytes("info"),Bytes.toBytes("nombre"),Bytes.toBytes(nombre));
                put.addColumn(Bytes.toBytes("info"),Bytes.toBytes("localizacion"),Bytes.toBytes(localizacion));
                put.addColumn(Bytes.toBytes("info"),Bytes.toBytes("ubicacion"),Bytes.toBytes(ubicacion));

                tabla.put(put);
                contador++;
            }

            System.out.println( "[HBASE] Campus importados: " + contador);
        }
    }



    public static void importarInstalaciones(Connection conexion, String rutaCSV) throws IOException {
        try (
            BufferedReader lector = new BufferedReader( new FileReader(rutaCSV));
            Table tabla = conexion.getTable( TableName.valueOf("instalacion"))
        ) {

            lector.readLine(); // Saltar cabeceira
            String linea;
            int contador = 0;

            while ((linea = lector.readLine()) != null) {

                if (linea.isBlank()) { continue; }

                // Dividir nas 7 columnas: A última contén o polígono con comas.
                String[] datos = linea.split(",", 7);

                if (datos.length != 7) {
                    throw new IOException( "Fila incorrecta: " + linea);
                }

                String id = datos[0].trim();
                String nombre = datos[1].trim();
                String capacidad = datos[2].trim();
                String idCampus = datos[3].trim();
                String localizacion = datos[4].trim();
                String superficie = datos[5].trim();
                String ubicacion = datos[6].trim();

                if (ubicacion.startsWith("\"") && ubicacion.endsWith("\"")) {
                    ubicacion = ubicacion.substring( 1, ubicacion.length() - 1);
                }

                Put put = new Put(Bytes.toBytes(id));

                put.addColumn(Bytes.toBytes("info"),Bytes.toBytes("nombre"), Bytes.toBytes(nombre));
                put.addColumn(Bytes.toBytes("info"),Bytes.toBytes("capacidad"),Bytes.toBytes(capacidad));
                put.addColumn(Bytes.toBytes("info"),Bytes.toBytes("localizacion"),Bytes.toBytes(localizacion));

                if (!superficie.isEmpty()) {
                    put.addColumn(Bytes.toBytes("info"),Bytes.toBytes("superficie"),Bytes.toBytes(superficie));
                }

                put.addColumn(Bytes.toBytes("info"), Bytes.toBytes("ubicacion"), Bytes.toBytes(ubicacion) );
                put.addColumn( Bytes.toBytes("campus"), Bytes.toBytes("id"), Bytes.toBytes(idCampus));

                tabla.put(put);
                contador++;
            }

            System.out.println("[HBASE] Instalaciones importadas: " + contador );
        }
    }



    public static void importarUsuarios(Connection conexion, String rutaCSV) throws IOException {

        try (
            BufferedReader lector = new BufferedReader(new FileReader(rutaCSV));
            Table tabla = conexion.getTable(TableName.valueOf("usuario"))
        ) {
            lector.readLine();

            String linea;
            int contador = 0;

            while ((linea = lector.readLine()) != null) {

                if (linea.isBlank()) continue;

                String[] datos = linea.split(",", 9);

                if (datos.length != 9) {
                    throw new IOException("Fila incorrecta: " + linea);
                }

                Put put = new Put(Bytes.toBytes(datos[0].trim()));

                String[] columnas = {"nombre", "apellidos", "correo", "dir_calle", "dir_numero", "dir_piso"};

                for (int i = 0; i < columnas.length; i++) {
                    put.addColumn(Bytes.toBytes("info"),Bytes.toBytes(columnas[i]),Bytes.toBytes(datos[i + 1].trim()));
                }

                put.addColumn(Bytes.toBytes("campus"),Bytes.toBytes("id"),Bytes.toBytes(datos[7].trim()));
                put.addColumn(Bytes.toBytes("info"),Bytes.toBytes("ubicacion"),Bytes.toBytes(datos[8].trim()));

                tabla.put(put);
                contador++;
            }

            System.out.println("[HBASE] Usuarios importados: " + contador);
        }
    }



    public static void importarMonitores(Connection conexion, String rutaCSV) throws IOException {
        try (
            BufferedReader lector = new BufferedReader(new FileReader(rutaCSV));
            Table tabla = conexion.getTable(TableName.valueOf("usuario"))
        ) {
            lector.readLine();

            String linea;
            int contador = 0;

            while ((linea = lector.readLine()) != null) {

                if (linea.isBlank()) continue;

                String[] datos = linea.split(",", 3);

                if (datos.length != 3) {
                    throw new IOException("Fila incorrecta: " + linea);
                }

                Put put = new Put(Bytes.toBytes(datos[0].trim()));

                put.addColumn(Bytes.toBytes("tipo"),Bytes.toBytes("monitor"),Bytes.toBytes("true"));
                put.addColumn(Bytes.toBytes("tipo"),Bytes.toBytes("especialidad"),Bytes.toBytes(datos[1].trim()));
                put.addColumn(Bytes.toBytes("tipo"),Bytes.toBytes("titulacion"),Bytes.toBytes(datos[2].trim()) );

                tabla.put(put);
                contador++;
            }

            System.out.println("[HBASE] Monitores importados: " + contador);
        }
    }



    public static void importarDeportistas(Connection conexion, String rutaCSV) throws IOException {
        try (
            BufferedReader lector = new BufferedReader(new FileReader(rutaCSV));
            Table tabla = conexion.getTable(TableName.valueOf("usuario"))
        ) {
            lector.readLine();

            String linea;
            int contador = 0;

            while ((linea = lector.readLine()) != null) {

                if (linea.isBlank()) continue;

                String[] datos = linea.split(",", 2);

                if (datos.length != 2) {
                    throw new IOException("Fila incorrecta: " + linea);
                }

                Put put = new Put(Bytes.toBytes(datos[0].trim()));

                put.addColumn(Bytes.toBytes("tipo"),Bytes.toBytes("deportista"),Bytes.toBytes("true") );

                put.addColumn(Bytes.toBytes("tipo"),Bytes.toBytes("elite"),Bytes.toBytes(datos[1].trim().toLowerCase()));

                tabla.put(put);
                contador++;
            }

            System.out.println("[HBASE] Deportistas importados: " + contador);
        }
    }



    public static void importarDisciplinas(Connection conexion, String rutaCSV) throws IOException {
        try (
            BufferedReader lector = new BufferedReader( new FileReader(rutaCSV) );
            Table tabla = conexion.getTable( TableName.valueOf("disciplina") )
        ) {

            lector.readLine(); // Saltar cabeceira
            String linea;
            int contador = 0;

            while ((linea = lector.readLine()) != null) {

                if (linea.isBlank()) {
                    continue;
                }

                // Conservamos columnas baleiras, como disciplina_padre
                String[] datos = linea.split(",(?=(?:[^\"]*\"[^\"]*\")*[^\"]*$)", -1);

                if (datos.length != 4) {
                    throw new IOException( "Fila incorrecta: " + linea);
                }

                String id = datos[0].trim();
                String nombre = datos[1].trim();
                String descripcion = datos[2].trim();
                String padre = datos[3].trim();

                // Eliminar comiñas exteriores da descrición
                if (descripcion.startsWith("\"") && descripcion.endsWith("\"")) {
                    descripcion = descripcion.substring( 1, descripcion.length() - 1);
                }

                Put put = new Put(Bytes.toBytes(id));

                put.addColumn( Bytes.toBytes("info"), Bytes.toBytes("nombre"), Bytes.toBytes(nombre));
                put.addColumn( Bytes.toBytes("info"), Bytes.toBytes("descripcion"), Bytes.toBytes(descripcion) );

                // Só gardamos o pai se existe
                if (!padre.isEmpty()) {
                    put.addColumn( Bytes.toBytes("jerarquia"), Bytes.toBytes("padre"), Bytes.toBytes(padre));
                }

                tabla.put(put);
                contador++;
            }

            System.out.println("[HBASE] Disciplinas importadas: " + contador);
        }
    }



    public static void importarActividades(Connection conexion, String rutaCSV)throws IOException {
        try (
            BufferedReader lector = new BufferedReader(new FileReader(rutaCSV));
            Table tabla = conexion.getTable(TableName.valueOf("actividad"))
        ) {

            lector.readLine(); // Saltar cabeceira
            String linea;
            int contador = 0;

            java.util.List<Put> lote = new java.util.ArrayList<>();

            while ((linea = lector.readLine()) != null) {
                if (linea.isBlank()) continue;
                String[] datos = linea.split(",", -1);

                if (datos.length != 9) {
                    throw new IOException("Fila incorrecta: " + linea);
                }

                String id = datos[0].trim();
                Put put = new Put(Bytes.toBytes(id));

                // Datos da actividade
                put.addColumn(Bytes.toBytes("info"), Bytes.toBytes("nombre"), Bytes.toBytes(datos[1].trim()) );
                put.addColumn( Bytes.toBytes("info"), Bytes.toBytes("descripcion"), Bytes.toBytes(datos[2].trim()) );
                put.addColumn( Bytes.toBytes("info"), Bytes.toBytes("fecha_ini"), Bytes.toBytes(datos[3].trim()) );
                put.addColumn(Bytes.toBytes("info"),Bytes.toBytes("fecha_fin"),Bytes.toBytes(datos[4].trim()) );
                put.addColumn(Bytes.toBytes("info"),Bytes.toBytes("plazas"),Bytes.toBytes(datos[5].trim()));

                // Referencias a outras entidades
                put.addColumn(Bytes.toBytes("instalacion"), Bytes.toBytes("id"), Bytes.toBytes(datos[6].trim()));
                put.addColumn( Bytes.toBytes("disciplina"), Bytes.toBytes("id"), Bytes.toBytes(datos[7].trim()));
                put.addColumn(Bytes.toBytes("monitor"), Bytes.toBytes("id"), Bytes.toBytes(datos[8].trim()));

                lote.add(put);
                contador++;

                // Inserción por lotes de 1000
                if (lote.size() >= 1000) {
                    tabla.put(lote);
                    lote.clear();
                }
            }

            if (!lote.isEmpty()) {
                tabla.put(lote);
            }

            System.out.println(
                "[HBASE] Actividades importadas: " + contador);
        }
    }



    public static void importarMateriales(Connection conexion, String rutaCSV) throws IOException {
        try (
            BufferedReader lector = new BufferedReader(new FileReader(rutaCSV));
            Table tabla = conexion.getTable(TableName.valueOf("material"))
        ) {

            lector.readLine(); // Saltar cabeceira
            String linea;
            int contador = 0;

            java.util.List<Put> lote = new java.util.ArrayList<>();

            while ((linea = lector.readLine()) != null) {
                if (linea.isBlank()) continue;

                // Respectamos as comas dentro das comiñas
                String[] datos = linea.split( ",(?=(?:[^\"]*\"[^\"]*\")*[^\"]*$)", -1);

                if (datos.length != 6) {
                    throw new IOException("Fila incorrecta: " + linea);
                }

                String id = datos[0].trim();
                Put put = new Put(Bytes.toBytes(id));

                // Información do material
                put.addColumn(Bytes.toBytes("info"), Bytes.toBytes("nombre"), Bytes.toBytes(datos[2].trim()) );

                String descripcion = datos[3].trim();

                if (descripcion.startsWith("\"") && descripcion.endsWith("\"")) {
                    descripcion = descripcion.substring( 1, descripcion.length() - 1 );
                }

                put.addColumn( Bytes.toBytes("info"), Bytes.toBytes("descripcion"), Bytes.toBytes(descripcion));

                // Instalación á que pertence
                put.addColumn( Bytes.toBytes("instalacion"), Bytes.toBytes("id"), Bytes.toBytes(datos[1].trim()));

                // Cantidades
                put.addColumn(Bytes.toBytes("stock"),Bytes.toBytes("total"),Bytes.toBytes(datos[4].trim()));
                put.addColumn(Bytes.toBytes("stock"),Bytes.toBytes("disponible"),Bytes.toBytes(datos[5].trim()));

                lote.add(put);
                contador++;

                if (lote.size() >= 1000) {
                    tabla.put(lote);
                    lote.clear();
                }
            }

            if (!lote.isEmpty()) {
                tabla.put(lote);
            }

            System.out.println("[HBASE] Materiales importados: " + contador);
        }
    }



    public static void importarInscripciones(Connection conexion, String rutaCSV) throws IOException {

        try (
            BufferedReader lector = new BufferedReader(new FileReader(rutaCSV));
            Table tabla = conexion.getTable(TableName.valueOf("inscripcion"))
        ) {

            lector.readLine(); // Saltar cabeceira
            String linea;
            int contador = 0;

            java.util.List<Put> lote = new java.util.ArrayList<>();

            while ((linea = lector.readLine()) != null) {
                if (linea.isBlank()) continue;
                String[] datos = linea.split(",", -1);

                if (datos.length != 3) {
                    throw new IOException("Fila incorrecta: " + linea);
                }

                String idActividad = datos[0].trim();
                String idDeportista = datos[1].trim();
                String fecha = datos[2].trim();

                // RowKey composta
                String rowkey = idDeportista + "#" + idActividad;

                Put put = new Put(Bytes.toBytes(rowkey));

                put.addColumn(Bytes.toBytes("info"),Bytes.toBytes("fecha_inscripcion"),Bytes.toBytes(fecha));
                put.addColumn(Bytes.toBytes("deportista"), Bytes.toBytes("id"), Bytes.toBytes(idDeportista));
                put.addColumn( Bytes.toBytes("actividad"), Bytes.toBytes("id"), Bytes.toBytes(idActividad));

                lote.add(put);
                contador++;

                // Inserción por lotes de 1000
                if (lote.size() >= 1000) {
                    tabla.put(lote);
                    lote.clear();
                }
            }

            if (!lote.isEmpty()) {
                tabla.put(lote);
            }

            System.out.println( "[HBASE] Inscripciones importadas: " + contador );
        }
    }



    public static void importarUtiliza(Connection conexion, String rutaCSV) throws IOException {
        try (
            BufferedReader lector = new BufferedReader(new FileReader(rutaCSV));
            Table tabla = conexion.getTable(TableName.valueOf("actividad"))
        ) {

            lector.readLine(); // Saltar cabeceira
            String linea;
            int contador = 0;

            java.util.List<Put> lote = new java.util.ArrayList<>();

            while ((linea = lector.readLine()) != null) {

                if (linea.isBlank()) continue;
                String[] datos = linea.split(",", -1);

                if (datos.length != 3) {
                    throw new IOException("Fila incorrecta: " + linea);
                }

                String idActividad = datos[0].trim();
                String idMaterial = datos[1].trim();
                String cantidad = datos[2].trim();

                Put put = new Put(Bytes.toBytes(idActividad));

                // Columna dinámica para cada material utilizado
                put.addColumn(Bytes.toBytes("estadisticas"),Bytes.toBytes("material_" + idMaterial),Bytes.toBytes(cantidad));

                lote.add(put);
                contador++;

                // Inserción por lotes de 1000
                if (lote.size() >= 1000) {
                    tabla.put(lote);
                    lote.clear();
                }
            }

            if (!lote.isEmpty()) {
                tabla.put(lote);
            }

            System.out.println("[HBASE] Usos de material importados: " + contador);
        }
    }



    public static void calcularInscritos(Connection conexion) throws IOException {

        java.util.Map<String, Integer> contadores = new java.util.HashMap<>();
        // 1. Contar as inscricións por actividade
        try (
            Table tabla = conexion.getTable(
                TableName.valueOf("inscripcion")
            );

            org.apache.hadoop.hbase.client.ResultScanner scanner = tabla .getScanner( new org.apache.hadoop.hbase.client.Scan().addColumn(Bytes.toBytes("actividad"), Bytes.toBytes("id") ))
        ) {

            for (org.apache.hadoop.hbase.client.Result resultado : scanner) {
                byte[] valor = resultado.getValue( Bytes.toBytes("actividad"), Bytes.toBytes("id")
                );

                if (valor == null) continue;
                String idActividad = Bytes.toString(valor);
                contadores.merge(idActividad, 1, Integer::sum);
            }
        }

        // 2. Gardar os contadores na táboa actividad
        try (
            Table tabla = conexion.getTable( TableName.valueOf("actividad") )
        ) {

            java.util.List<Put> lote = new java.util.ArrayList<>();
            for (java.util.Map.Entry<String, Integer> entrada : contadores.entrySet()) {

                Put put = new Put( Bytes.toBytes(entrada.getKey()));
                put.addColumn(Bytes.toBytes("estadisticas"),Bytes.toBytes("inscritos"), Bytes.toBytes(entrada.getValue().toString()));
                lote.add(put);

                if (lote.size() >= 1000) {
                    tabla.put(lote);
                    lote.clear();
                }
            }

            if (!lote.isEmpty()) {
                tabla.put(lote);
            }
        }

        System.out.println("[HBASE] Contadores de inscritos calculados correctamente.");
    }




}
