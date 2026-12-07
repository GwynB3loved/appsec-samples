package lab;

import io.restassured.RestAssured;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.anyOf;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;

/**
 * Access-control checks (OWASP A01:2025 Broken Access Control) against the fictional RecordsApi,
 * with REST Assured and JUnit 5. The same five checks as AccessControlSpec.scala.
 */
class AccessControlTest {

    private static RecordsApi api;

    @BeforeAll
    static void startApi() throws Exception {
        api = RecordsApi.start(0);
        RestAssured.baseURI = "http://127.0.0.1";
        RestAssured.port = api.port();
    }

    @AfterAll
    static void stopApi() {
        api.stop();
    }

    @Test
    @DisplayName("A01: no token gives 401")
    void noTokenIsRefused() {
        given()
        .when().get("/api/records/101")
        .then().statusCode(401);
    }

    @Test
    @DisplayName("A01: a user calling an admin route gets 403")
    void wrongRoleIsForbidden() {
        given().auth().oauth2(RecordsApi.ALICE)
        .when().get("/api/admin/records")
        .then().statusCode(403);
    }

    @Test
    @DisplayName("control: an admin can call the admin route (200)")
    void adminCanList() {
        given().auth().oauth2(RecordsApi.ADMIN)
        .when().get("/api/admin/records")
        .then().statusCode(200);
    }

    @Test
    @DisplayName("A01: a user can read their own record (200)")
    void ownRecordIsReadable() {
        given().auth().oauth2(RecordsApi.ALICE)
        .when().get("/api/records/101")
        .then().statusCode(200).body("owner", equalTo("alice"));
    }

    @Test
    @DisplayName("A01: a user cannot read another user's record (403 or 404, no data)")
    void otherUsersRecordIsHidden() {
        given().auth().oauth2(RecordsApi.ALICE)
        .when().get("/api/records/102")
        .then().statusCode(anyOf(is(403), is(404)))
               .body(not(containsString("bob")))
               .body(not(containsString("Fictional note B")));
    }
}
