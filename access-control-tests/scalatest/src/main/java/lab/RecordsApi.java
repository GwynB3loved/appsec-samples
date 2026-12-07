package lab;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import java.util.TreeMap;

/**
 * A tiny, fictional records API for access-control tests. It uses only the JDK's built-in HTTP server,
 * binds to 127.0.0.1 on a free port, and holds two made-up records in memory. Only GET is allowed.
 *
 * <p>Routes:
 * <ul>
 *   <li>{@code GET /api/records/{id}}: a signed-in user may read their own record; an admin may read any.</li>
 *   <li>{@code GET /api/admin/records}: admins only.</li>
 * </ul>
 *
 * <p>Planted fault for the finding sample: when the environment variable {@code LAB_FAULT} is {@code bola},
 * the owner check in {@link #records} is skipped, so a user can read another user's record (OWASP A01:2025,
 * Broken Access Control; OWASP API1:2023, Broken Object Level Authorization). The default build has no fault.
 */
public final class RecordsApi {

    /** Fictional bearer tokens. */
    public static final String ALICE = "token-alice";
    public static final String BOB = "token-bob";
    public static final String ADMIN = "token-admin";

    private record User(String name, String role) { }

    private record Rec(int id, String owner, String title) {
        String json() {
            return "{\"id\":" + id + ",\"owner\":\"" + owner + "\",\"title\":\"" + title + "\"}";
        }
    }

    private static final Map<String, User> TOKENS = Map.of(
            ALICE, new User("alice", "user"),
            BOB, new User("bob", "user"),
            ADMIN, new User("admin", "admin"));

    private static final Map<Integer, Rec> RECORDS = new TreeMap<>(Map.of(
            101, new Rec(101, "alice", "Fictional note A"),
            102, new Rec(102, "bob", "Fictional note B")));

    private final HttpServer server;
    private final boolean bolaFault;

    private RecordsApi(HttpServer server, boolean bolaFault) {
        this.server = server;
        this.bolaFault = bolaFault;
    }

    /** Starts the API on the loopback address. Port 0 picks a free port. */
    public static RecordsApi start(int port) throws IOException {
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        RecordsApi api = new RecordsApi(server, "bola".equals(System.getenv("LAB_FAULT")));
        server.createContext("/api/records/", api::records);
        server.createContext("/api/admin/records", api::adminRecords);
        server.start();
        return api;
    }

    public int port() {
        return server.getAddress().getPort();
    }

    public void stop() {
        server.stop(0);
    }

    /** Returns the signed-in user, or null when the bearer token is missing or unknown. */
    private static User auth(HttpExchange ex) {
        String header = ex.getRequestHeaders().getFirst("Authorization");
        // The scheme name is case-insensitive (RFC 7235); the token itself is not.
        if (header == null || !header.regionMatches(true, 0, "Bearer ", 0, 7)) {
            return null;
        }
        return TOKENS.get(header.substring(7));
    }

    /** Only GET is allowed; any other method gets 405. */
    private static boolean onlyGet(HttpExchange ex) throws IOException {
        if ("GET".equals(ex.getRequestMethod())) {
            return true;
        }
        ex.getResponseHeaders().set("Allow", "GET");
        respond(ex, 405, "{\"error\":\"method not allowed\"}");
        return false;
    }

    private void records(HttpExchange ex) throws IOException {
        if (!onlyGet(ex)) {
            return;
        }
        User user = auth(ex);
        if (user == null) {
            respond(ex, 401, "{\"error\":\"unauthorized\"}");
            return;
        }
        Rec rec;
        try {
            rec = RECORDS.get(Integer.parseInt(ex.getRequestURI().getPath().substring("/api/records/".length())));
        } catch (NumberFormatException e) {
            respond(ex, 400, "{\"error\":\"bad id\"}");
            return;
        }
        boolean allowed = rec != null
                && (bolaFault || rec.owner().equals(user.name()) || user.role().equals("admin"));
        if (!allowed) {
            // Same answer for "not yours" and "does not exist", so the response does not reveal which ids exist.
            respond(ex, 404, "{\"error\":\"not found\"}");
            return;
        }
        respond(ex, 200, rec.json());
    }

    private void adminRecords(HttpExchange ex) throws IOException {
        if (!onlyGet(ex)) {
            return;
        }
        if (!ex.getRequestURI().getPath().equals("/api/admin/records")) {
            respond(ex, 404, "{\"error\":\"not found\"}");
            return;
        }
        User user = auth(ex);
        if (user == null) {
            respond(ex, 401, "{\"error\":\"unauthorized\"}");
            return;
        }
        if (!user.role().equals("admin")) {
            respond(ex, 403, "{\"error\":\"forbidden\"}");
            return;
        }
        StringBuilder body = new StringBuilder("[");
        for (Rec rec : RECORDS.values()) {
            if (body.length() > 1) {
                body.append(',');
            }
            body.append(rec.json());
        }
        respond(ex, 200, body.append(']').toString());
    }

    private static void respond(HttpExchange ex, int status, String json) throws IOException {
        byte[] bytes = json.getBytes(StandardCharsets.UTF_8);
        ex.getResponseHeaders().set("Content-Type", "application/json");
        ex.sendResponseHeaders(status, bytes.length);
        try (OutputStream out = ex.getResponseBody()) {
            out.write(bytes);
        }
    }
}
