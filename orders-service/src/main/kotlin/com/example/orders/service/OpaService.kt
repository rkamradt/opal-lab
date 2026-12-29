package com.example.orders.service

import org.springframework.beans.factory.annotation.Value
import org.springframework.http.MediaType
import org.springframework.http.client.SimpleClientHttpRequestFactory
import org.springframework.stereotype.Service
import org.springframework.web.client.RestClient
import java.time.Duration

class OpaUnavailableException(message: String) : RuntimeException(message)

@Service
class OpaService(@Value("\${OPA_URL:http://127.0.0.1:8181}") opaUrl: String) {

    private val restClient: RestClient = run {
        val factory = SimpleClientHttpRequestFactory().apply {
            setConnectTimeout(Duration.ofSeconds(2))
            setReadTimeout(Duration.ofSeconds(2))
        }
        RestClient.builder()
            .requestFactory(factory)
            .baseUrl(opaUrl)
            .build()
    }

    fun getRowFilter(userId: String): String {
        try {
            @Suppress("UNCHECKED_CAST")
            val response = restClient.post()
                .uri("/v1/compile/orders/include")
                .contentType(MediaType.APPLICATION_JSON)
                .accept(MediaType.parseMediaType("application/vnd.opa.sql.sqlite+json"))
                .body(mapOf("input" to mapOf("user" to mapOf("sub" to userId))))
                .retrieve()
                .body(Map::class.java) as? Map<String, Any?>

            val result = response?.get("result") as? Map<*, *>
            val query = (result?.get("query") as? String)?.trim() ?: ""
            return if (query.startsWith("WHERE ")) {
                "(${query.removePrefix("WHERE ")})"
            } else {
                "1 = 0"
            }
        } catch (e: Exception) {
            throw OpaUnavailableException("authorization unavailable: ${e.message}")
        }
    }
}
