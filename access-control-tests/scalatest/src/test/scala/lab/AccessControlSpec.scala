package lab

import java.net.URI
import java.net.http.{HttpClient, HttpRequest, HttpResponse}

import org.scalatest.BeforeAndAfterAll
import org.scalatest.funsuite.AnyFunSuite
import org.scalatest.matchers.should.Matchers

/** Access-control checks (OWASP A01:2025 Broken Access Control) against the fictional RecordsApi.
  * The same five checks as AccessControlTest.java, written in ScalaTest. */
class AccessControlSpec extends AnyFunSuite with Matchers with BeforeAndAfterAll {

  private val api = RecordsApi.start(0)
  private val base = s"http://127.0.0.1:${api.port()}"
  private val http = HttpClient.newHttpClient()

  override def afterAll(): Unit = api.stop()

  private def get(path: String, token: Option[String] = None): HttpResponse[String] = {
    val request = HttpRequest.newBuilder(URI.create(base + path)).GET()
    token.foreach(t => request.header("Authorization", s"Bearer $t"))
    http.send(request.build(), HttpResponse.BodyHandlers.ofString())
  }

  test("A01: no token gives 401") {
    get("/api/records/101").statusCode() shouldBe 401
  }

  test("A01: a user calling an admin route gets 403") {
    get("/api/admin/records", Some(RecordsApi.ALICE)).statusCode() shouldBe 403
  }

  test("control: an admin can call the admin route (200)") {
    get("/api/admin/records", Some(RecordsApi.ADMIN)).statusCode() shouldBe 200
  }

  test("A01: a user can read their own record (200)") {
    val response = get("/api/records/101", Some(RecordsApi.ALICE))
    response.statusCode() shouldBe 200
    response.body() should include ("\"owner\":\"alice\"")
  }

  test("A01: a user cannot read another user's record (403 or 404, no data)") {
    val response = get("/api/records/102", Some(RecordsApi.ALICE))
    Set(403, 404) should contain (response.statusCode())
    response.body() should not include ("bob")
    response.body() should not include ("Fictional note B")
  }
}
