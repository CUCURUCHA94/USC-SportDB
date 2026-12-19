import java.io.IOException;
import java.util.*;
import org.apache.hadoop.hbase.CompareOperator;
import org.apache.hadoop.hbase.TableName;
import org.apache.hadoop.hbase.client.*;
import org.apache.hadoop.hbase.filter.SingleColumnValueFilter;
import org.apache.hadoop.hbase.filter.SubstringComparator;
import org.apache.hadoop.hbase.util.Bytes;

public class ConsultasHBase {

    private static final byte[] F_INFO = Bytes.toBytes("info");
    private static final byte[] F_EST = Bytes.toBytes("estadisticas");
    private static final byte[] F_JER = Bytes.toBytes("jerarquia");
    private static final byte[] F_CAMPUS = Bytes.toBytes("campus");
    private static final byte[] F_INST = Bytes.toBytes("instalacion");
    private static final byte[] F_DISC = Bytes.toBytes("disciplina");

    private static final byte[] Q_ID = Bytes.toBytes("id");
    private static final byte[] Q_NOMBRE = Bytes.toBytes("nombre");
    private static final byte[] Q_APELLIDOS = Bytes.toBytes("apellidos");
    private static final byte[] Q_DESC = Bytes.toBytes("descripcion");
    private static final byte[] Q_PLAZAS = Bytes.toBytes("plazas");
    private static final byte[] Q_INSCRITOS = Bytes.toBytes("inscritos");
    private static final byte[] Q_PADRE = Bytes.toBytes("padre");
    private static final byte[] Q_UBICACION = Bytes.toBytes("ubicacion");
    private static final byte[] Q_TOTAL = Bytes.toBytes("total");
    private static final byte[] Q_DISP = Bytes.toBytes("disponible");

    public static void ocupacionActividades(Connection con) throws IOException {
        List<String[]> filas = new ArrayList<>();
        Scan scan = new Scan().addColumn(F_INFO, Q_NOMBRE).addColumn(F_INFO, Q_PLAZAS).addColumn(F_EST, Q_INSCRITOS);

        try (Table t = con.getTable(TableName.valueOf("actividad")); ResultScanner sc = t.getScanner(scan)) {
            for (Result r : sc) {
                String nombre = str(r, F_INFO, Q_NOMBRE);
                Integer plazas = intOrNull(r, F_INFO, Q_PLAZAS);
                if (nombre == null || plazas == null) continue;

                int inscritos = intVal(r, F_EST, Q_INSCRITOS, 0);
                double ocu = plazas > 0 ? 100.0 * inscritos / plazas : 0.0;
                filas.add(new String[]{
                    nombre, String.valueOf(plazas), String.valueOf(inscritos),
                    String.valueOf(plazas - inscritos), String.format(Locale.US, "%.2f", ocu)
                });
            }
        }

        filas.sort(Comparator.comparingDouble((String[] f) -> Double.parseDouble(f[4])).reversed()
            .thenComparing(Comparator.comparingInt((String[] f) -> Integer.parseInt(f[1])).reversed()));

        System.out.println("\n=== OCUPACIÓN DAS ACTIVIDADES ===");
        System.out.printf("%-30s %10s %12s %12s %12s%n", "Actividad", "Plazas", "Inscritos", "Libres", "Ocupación %");
        for (String[] f : filas) {
            System.out.printf("%-30s %10s %12s %12s %12s%n", f[0], f[1], f[2], f[3], f[4]);
        }
        System.out.println("[HBASE] Actividades consultadas: " + filas.size());
    }





    public static void instalacionesMaterial(Connection con, int umbral) throws IOException {
        Map<String, int[]> acc = new HashMap<>();
        Scan scan = new Scan().addColumn(F_INST, Q_ID).addFamily(F_EST);

        try (Table t = con.getTable(TableName.valueOf("actividad")); ResultScanner sc = t.getScanner(scan)) {
            for (Result r : sc) {
                String idInst = str(r, F_INST, Q_ID);
                if (idInst == null) continue;
                int total = (int) sumarMateriales(r);
                if (total <= umbral) continue;
                int[] v = acc.computeIfAbsent(idInst, k -> new int[2]);
                v[0]++;
                v[1] += total;
            }
        }

        var orden = new ArrayList<>(acc.entrySet());
        orden.sort((a, b) -> Integer.compare(b.getValue()[1], a.getValue()[1]));

        System.out.println("\n=== INSTALACIÓNS E MATERIAL ===");
        System.out.printf("%-35s %15s %18s %18s%n", "Instalación", "Actividades", "Total material", "Media material");
        try (Table tInst = con.getTable(TableName.valueOf("instalacion"))) {
            for (var e : orden) {
                int[] v = e.getValue();
                System.out.printf("%-35s %15d %18d %18.2f%n", nombre(tInst, e.getKey()), v[0], v[1], (double) v[1] / v[0]);
            }
        }
    }





    public static void disciplinaDescendiente(Connection con, String idInicial) throws IOException {
        Map<String, String> nombres = new HashMap<>(), padres = new HashMap<>();
        Scan scanDisc = new Scan().addColumn(F_INFO, Q_NOMBRE).addColumn(F_JER, Q_PADRE);

        try (Table t = con.getTable(TableName.valueOf("disciplina")); ResultScanner sc = t.getScanner(scanDisc)) {
            for (Result r : sc) {
                String id = Bytes.toString(r.getRow());
                if (str(r, F_INFO, Q_NOMBRE) != null) nombres.put(id, str(r, F_INFO, Q_NOMBRE));
                if (str(r, F_JER, Q_PADRE) != null) padres.put(id, str(r, F_JER, Q_PADRE));
            }
        }
        if (!nombres.containsKey(idInicial)) {
            System.out.println("[HBASE] Disciplina non atopada: " + idInicial);
            return;
        }

        Map<String, Integer> prof = new HashMap<>();
        ArrayDeque<String> cola = new ArrayDeque<>(List.of(idInicial));
        prof.put(idInicial, 0);
        while (!cola.isEmpty()) {
            String actual = cola.poll();
            int nivel = prof.get(actual);
            for (var e : padres.entrySet()) {
                if (e.getValue().equals(actual) && prof.putIfAbsent(e.getKey(), nivel + 1) == null) {
                    cola.add(e.getKey());
                }
            }
        }

        Map<String, Integer> acts = new HashMap<>();
        try (Table t = con.getTable(TableName.valueOf("actividad"));
             ResultScanner sc = t.getScanner(new Scan().addColumn(F_DISC, Q_ID))) {
            for (Result r : sc) {
                String idD = str(r, F_DISC, Q_ID);
                if (idD != null && prof.containsKey(idD)) acts.merge(idD, 1, Integer::sum);
            }
        }

        String sel = null;
        int maxProf = -1, maxAct = -1;
        for (var e : prof.entrySet()) {
            int p = e.getValue(), n = acts.getOrDefault(e.getKey(), 0);
            if (p > maxProf || (p == maxProf && n > maxAct)) {
                sel = e.getKey(); maxProf = p; maxAct = n;
            }
        }

        LinkedList<String> camino = new LinkedList<>();
        for (String cur = sel; cur != null; cur = padres.get(cur)) {
            camino.addFirst(nombres.getOrDefault(cur, cur));
            if (cur.equals(idInicial)) break;
        }

        System.out.println("\n=== DISCIPLINA DESCENDENTE ===");
        System.out.println("Disciplina: " + nombres.get(sel));
        System.out.println("Profundidade: " + maxProf);
        System.out.println("Camiño: " + String.join(" > ", camino));
        System.out.println("Número de actividades: " + maxAct);
    }





    public static void disciplinaAscendente(Connection con, String idActividad) throws IOException {
        String idDiscInicial;
        try (Table t = con.getTable(TableName.valueOf("actividad"))) {
            idDiscInicial = str(t.get(new Get(Bytes.toBytes(idActividad))), F_DISC, Q_ID);
            if (idDiscInicial == null) {
                System.out.println("[HBASE] Actividade non atopada: " + idActividad);
                return;
            }
        }

        List<String[]> asc = new ArrayList<>();
        Set<String> visitados = new HashSet<>();
        try (Table t = con.getTable(TableName.valueOf("disciplina"))) {
            for (String cur = idDiscInicial; cur != null && visitados.add(cur); ) {
                Result r = t.get(new Get(Bytes.toBytes(cur)));
                if (r.isEmpty()) break;
                asc.add(new String[]{cur, str(r, F_INFO, Q_NOMBRE, cur)});
                cur = str(r, F_JER, Q_PADRE);
            }
        }

        Map<String, double[]> stats = new HashMap<>();
        List<Object[]> hermanas = new ArrayList<>();
        Scan scanAct = new Scan().addFamily(F_INFO).addFamily(F_DISC).addFamily(F_EST);

        try (Table t = con.getTable(TableName.valueOf("actividad")); ResultScanner sc = t.getScanner(scanAct)) {
            for (Result r : sc) {
                String idD = str(r, F_DISC, Q_ID);
                Integer plazas = intOrNull(r, F_INFO, Q_PLAZAS);
                if (idD == null || plazas == null || plazas <= 0) continue;

                double ocu = 100.0 * intVal(r, F_EST, Q_INSCRITOS, 0) / plazas;
                double[] v = stats.computeIfAbsent(idD, k -> new double[2]);
                v[0] += ocu; v[1]++;

                if (idD.equals(idDiscInicial)) {
                    hermanas.add(new Object[]{
                        Bytes.toString(r.getRow()), str(r, F_INFO, Q_NOMBRE, ""), ocu, (int) sumarMateriales(r)
                    });
                }
            }
        }

        System.out.println("\n=== DISCIPLINA ASCENDENTE ===");
        System.out.printf("%-10s %-35s %-25s %15s%n", "ID", "Nombre", "Tipo", "Ocupación");
        for (String[] d : asc) {
            double[] v = stats.get(d[0]);
            String media = (v == null || v[1] == 0) ? "NULL" : String.format(Locale.US, "%.2f", v[0] / v[1]);
            System.out.printf("%-10s %-35s %-25s %15s%n", d[0], d[1], "Disciplina", media);
        }

        hermanas.sort((a, b) -> {
            int cmp = Double.compare((double) b[2], (double) a[2]);
            return cmp != 0 ? cmp : Integer.compare((int) a[3], (int) b[3]);
        });
        if (!hermanas.isEmpty()) {
            Object[] m = hermanas.get(0);
            System.out.printf("%-10s %-35s %-25s %15.2f%n", m[0], m[1], "Actividad mas ocupación", (double) m[2]);
        }
    }






    public static void actividadesDescripcion(Connection con, String texto, double minimo) throws IOException {
        Map<String, long[]> grupos = new HashMap<>(); // [cantidad, sumaPlazas]
        Scan scan = new Scan()
            .addColumn(F_INFO, Q_NOMBRE).addColumn(F_INFO, Q_DESC).addColumn(F_INFO, Q_PLAZAS)
            .addColumn(F_INST, Q_ID).addColumn(F_DISC, Q_ID)
            .setFilter(filtroDesc(texto));

        try (Table t = con.getTable(TableName.valueOf("actividad")); ResultScanner sc = t.getScanner(scan)) {
            for (Result r : sc) {
                String inst = str(r, F_INST, Q_ID), disc = str(r, F_DISC, Q_ID);
                Integer plazas = intOrNull(r, F_INFO, Q_PLAZAS);
                if (inst == null || disc == null || plazas == null) continue;
                long[] g = grupos.computeIfAbsent(inst + "#" + disc, k -> new long[2]);
                g[0]++; g[1] += plazas;
            }
        }

        List<Object[]> res = new ArrayList<>();
        for (var e : grupos.entrySet()) {
            double media = (double) e.getValue()[1] / e.getValue()[0];
            if (media > minimo) res.add(new Object[]{e.getKey(), (int) e.getValue()[0], media});
        }
        res.sort((a, b) -> Double.compare((double) b[2], (double) a[2]));

        System.out.println("\n=== ACTIVIDADES POR DESCRICIÓN ===");
        try (Table tInst = con.getTable(TableName.valueOf("instalacion"));
             Table tDisc = con.getTable(TableName.valueOf("disciplina"))) {
            for (Object[] f : res) {
                String[] ids = ((String) f[0]).split("#", 2);
                System.out.printf("Instalación: %s | Disciplina: %s | Actividades: %d | Media plazas: %.2f%n",
                    nombre(tInst, ids[0]), nombre(tDisc, ids[1]), (int) f[1], (double) f[2]);
            }
        }
    }






    public static void materialDescripcion(Connection con, String texto) throws IOException {
        Map<String, Long> uso = new HashMap<>();
        try (Table t = con.getTable(TableName.valueOf("actividad"));
             ResultScanner sc = t.getScanner(new Scan().addFamily(F_EST))) {
            for (Result r : sc) {
                NavigableMap<byte[], byte[]> mats = r.getFamilyMap(F_EST);
                if (mats == null) continue;
                for (var e : mats.entrySet()) {
                    String col = Bytes.toString(e.getKey());
                    if (col.startsWith("material_")) {
                        uso.merge(col.substring(9), Long.parseLong(Bytes.toString(e.getValue())), Long::sum);
                    }
                }
            }
        }

        class Grupo { int tipos, val; long total, disp, usado; double sumPct; }
        Map<String, Grupo> grupos = new HashMap<>();
        Scan scan = new Scan()
            .addColumn(F_INFO, Q_DESC).addColumn(Bytes.toBytes("stock"), Q_TOTAL)
            .addColumn(Bytes.toBytes("stock"), Q_DISP).addColumn(F_INST, Q_ID)
            .setFilter(filtroDesc(texto));

        try (Table t = con.getTable(TableName.valueOf("material")); ResultScanner sc = t.getScanner(scan)) {
            for (Result r : sc) {
                String idInst = str(r, F_INST, Q_ID);
                String totS = str(r, Bytes.toBytes("stock"), Q_TOTAL);
                String dispS = str(r, Bytes.toBytes("stock"), Q_DISP);
                if (idInst == null || totS == null || dispS == null) continue;

                long tot = Long.parseLong(totS), disp = Long.parseLong(dispS);
                long usado = uso.getOrDefault(Bytes.toString(r.getRow()), 0L);
                Grupo g = grupos.computeIfAbsent(idInst, k -> new Grupo());
                g.tipos++; g.total += tot; g.disp += disp; g.usado += usado;
                if (tot != 0) { g.sumPct += 100.0 * usado / tot; g.val++; }
            }
        }

        if (grupos.isEmpty()) {
            System.out.println("[HBASE] Non se atoparon materiais.");
            return;
        }
        long maxD = grupos.values().stream().mapToLong(g -> g.disp).max().orElse(Long.MIN_VALUE);
        long minD = grupos.values().stream().mapToLong(g -> g.disp).min().orElse(Long.MAX_VALUE);

        System.out.println("\n=== MATERIAIS POR DESCRICIÓN ===");
        List<String> ids = new ArrayList<>(grupos.keySet());
        Collections.sort(ids);
        try (Table tInst = con.getTable(TableName.valueOf("instalacion"))) {
            for (String id : ids) {
                Grupo g = grupos.get(id);
                if (g.disp != maxD && g.disp != minD) continue;
                String cat = g.disp == maxD ? "Mayor disponibilidad" : "Menor disponibilidad";
                String media = g.val == 0 ? "NULL" : String.format(Locale.US, "%.2f", g.sumPct / g.val);
                System.out.printf("%s | %s | Tipos: %d | Total: %d | Disponible: %d | Utilizado: %d | Media utilización: %s%%%n",
                    cat, nombre(tInst, id), g.tipos, g.total, g.disp, g.usado, media);
            }
        }
    }






    public static void usuariosCampus(Connection con, double distMax) throws IOException {
        Map<String, double[]> centros = new HashMap<>();
        Map<String, String> nombres = new HashMap<>();
        Scan scanC = new Scan().addColumn(F_INFO, Q_NOMBRE).addColumn(F_INFO, Q_UBICACION);

        try (Table t = con.getTable(TableName.valueOf("campus")); ResultScanner sc = t.getScanner(scanC)) {
            for (Result r : sc) {
                String wkt = str(r, F_INFO, Q_UBICACION);
                if (wkt == null) continue;
                double[] c = centroPoligono(wkt);
                if (c == null) continue;
                String id = Bytes.toString(r.getRow());
                centros.put(id, c);
                nombres.put(id, str(r, F_INFO, Q_NOMBRE, id));
            }
        }

        List<Object[]> res = new ArrayList<>();
        Scan scanU = new Scan().addColumn(F_INFO, Q_NOMBRE).addColumn(F_INFO, Q_APELLIDOS)
            .addColumn(F_INFO, Q_UBICACION).addColumn(F_CAMPUS, Q_ID);

        try (Table t = con.getTable(TableName.valueOf("usuario")); ResultScanner sc = t.getScanner(scanU)) {
            for (Result r : sc) {
                String idC = str(r, F_CAMPUS, Q_ID), wkt = str(r, F_INFO, Q_UBICACION);
                double[] c = idC == null ? null : centros.get(idC);
                if (c == null || wkt == null) continue;
                double[] p = punto(wkt);
                double d = haversine(p[1], p[0], c[1], c[0]);
                if (d <= distMax) {
                    res.add(new Object[]{str(r, F_INFO, Q_NOMBRE, ""), str(r, F_INFO, Q_APELLIDOS, ""), nombres.get(idC), d});
                }
            }
        }
        res.sort(Comparator.comparingDouble(a -> (double) a[3]));

        System.out.println("\n=== USUARIOS PRÓXIMOS AO CAMPUS ===");
        for (Object[] r : res) System.out.printf("%s %s | Campus: %s | Distancia: %.2f m%n", r[0], r[1], r[2], (double) r[3]);
        System.out.println("[HBASE] Usuarios encontrados: " + res.size());
    }






    public static void actividadesCercanas(Connection con, double distMax, String idDisc) throws IOException {
        String nomDisc;
        try (Table t = con.getTable(TableName.valueOf("disciplina"))) {
            nomDisc = nombre(t, idDisc);
        }

        Map<String, Set<String>> acts = new HashMap<>();
        try (Table t = con.getTable(TableName.valueOf("actividad"));
             ResultScanner sc = t.getScanner(new Scan().addColumn(F_INST, Q_ID).addColumn(F_DISC, Q_ID))) {
            for (Result r : sc) {
                if (idDisc.equals(str(r, F_DISC, Q_ID)) && str(r, F_INST, Q_ID) != null) {
                    acts.computeIfAbsent(str(r, F_INST, Q_ID), k -> new HashSet<>()).add(Bytes.toString(r.getRow()));
                }
            }
        }

        Map<String, double[]> coords = new HashMap<>();
        try (Table t = con.getTable(TableName.valueOf("instalacion"));
             ResultScanner sc = t.getScanner(new Scan().addColumn(F_INFO, Q_UBICACION))) {
            for (Result r : sc) {
                String id = Bytes.toString(r.getRow()), wkt = str(r, F_INFO, Q_UBICACION);
                if (!acts.containsKey(id) || wkt == null) continue;
                double[] c = centroPoligono(wkt);
                if (c != null) coords.put(id, c);
            }
        }

        List<Object[]> res = new ArrayList<>();
        Scan scanU = new Scan().addColumn(F_INFO, Q_NOMBRE).addColumn(F_INFO, Q_APELLIDOS).addColumn(F_INFO, Q_UBICACION);
        try (Table t = con.getTable(TableName.valueOf("usuario")); ResultScanner sc = t.getScanner(scanU)) {
            for (Result r : sc) {
                String wkt = str(r, F_INFO, Q_UBICACION);
                if (wkt == null) continue;
                double[] p = punto(wkt);
                int nAct = 0, nInst = 0;
                double minD = Double.MAX_VALUE;
                for (var e : coords.entrySet()) {
                    double d = haversine(p[1], p[0], e.getValue()[1], e.getValue()[0]);
                    if (d <= distMax) {
                        nInst++;
                        nAct += acts.get(e.getKey()).size();
                        minD = Math.min(minD, d);
                    }
                }
                if (nInst > 0) {
                    res.add(new Object[]{str(r, F_INFO, Q_NOMBRE, ""), str(r, F_INFO, Q_APELLIDOS, ""), nomDisc, nAct, nInst, minD});
                }
            }
        }
        res.sort((a, b) -> Integer.compare((int) b[3], (int) a[3]));

        System.out.println("\n=== ACTIVIDADES CERCANAS ===");
        for (Object[] r : res) {
            System.out.printf("%s %s | Disciplina: %s | Actividades: %d | Instalacións: %d | Distancia mínima: %.2f m%n",
                r[0], r[1], r[2], r[3], r[4], (double) r[5]);
        }
        System.out.println("[HBASE] Usuarios encontrados: " + res.size());
    }












    private static SingleColumnValueFilter filtroDesc(String texto) {
        SingleColumnValueFilter f = new SingleColumnValueFilter(
            F_INFO, Q_DESC, CompareOperator.EQUAL, new SubstringComparator(texto.toLowerCase(Locale.ROOT)));
        f.setFilterIfMissing(true);
        return f;
    }

    private static long sumarMateriales(Result r) {
        NavigableMap<byte[], byte[]> mats = r.getFamilyMap(F_EST);
        if (mats == null) return 0;
        long total = 0;
        for (var e : mats.entrySet()) {
            if (Bytes.toString(e.getKey()).startsWith("material_")) {
                total += Integer.parseInt(Bytes.toString(e.getValue()));
            }
        }
        return total;
    }

    private static String nombre(Table t, String id) throws IOException {
        Get g = new Get(Bytes.toBytes(id)).addColumn(F_INFO, Q_NOMBRE);
        return str(t.get(g), F_INFO, Q_NOMBRE, id);
    }

    private static String str(Result r, byte[] f, byte[] q) {
        byte[] v = r.getValue(f, q);
        return v == null ? null : Bytes.toString(v);
    }

    private static String str(Result r, byte[] f, byte[] q, String def) {
        String s = str(r, f, q);
        return s == null ? def : s;
    }

    private static Integer intOrNull(Result r, byte[] f, byte[] q) {
        String s = str(r, f, q);
        return s == null ? null : Integer.parseInt(s);
    }

    private static int intVal(Result r, byte[] f, byte[] q, int def) {
        Integer v = intOrNull(r, f, q);
        return v == null ? def : v;
    }

    private static double[] centroPoligono(String wkt) {
        String[] pts = wkt.substring(wkt.indexOf("((") + 2, wkt.indexOf("))")).split(",");
        double lon = 0, lat = 0;
        int n = 0;
        for (int i = 0; i < pts.length - 1; i++) {
            String[] xy = pts[i].trim().split("\\s+");
            lon += Double.parseDouble(xy[0]); lat += Double.parseDouble(xy[1]); n++;
        }
        return n == 0 ? null : new double[]{lon / n, lat / n};
    }

    private static double[] punto(String wkt) {
        String[] xy = wkt.substring(wkt.indexOf("(") + 1, wkt.indexOf(")")).trim().split("\\s+");
        return new double[]{Double.parseDouble(xy[0]), Double.parseDouble(xy[1])};
    }

    private static double haversine(double lat1, double lon1, double lat2, double lon2) {
        double rLat1 = Math.toRadians(lat1), rLat2 = Math.toRadians(lat2);
        double dLat = Math.toRadians(lat2 - lat1), dLon = Math.toRadians(lon2 - lon1);
        double a = Math.pow(Math.sin(dLat / 2), 2) + Math.cos(rLat1) * Math.cos(rLat2) * Math.pow(Math.sin(dLon / 2), 2);
        return 2 * 6371000.0 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    }
}


