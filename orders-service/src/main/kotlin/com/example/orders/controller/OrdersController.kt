package com.example.orders.controller

import com.example.orders.service.OpaUnavailableException
import com.example.orders.service.OrdersService
import org.springframework.http.ResponseEntity
import org.springframework.web.bind.annotation.*

@RestController
class OrdersController(private val ordersService: OrdersService) {

    @GetMapping("/health")
    fun health() = "ok"

    @GetMapping("/orders")
    fun listOrders(
        @RequestHeader("x-user-id", required = false) userId: String?,
        @RequestHeader("x-visible-fields", required = false) visibleFields: String?
    ): ResponseEntity<*> {
        userId ?: return ResponseEntity.status(403).body(mapOf("error" to "no identity from the proxy"))
        return try {
            ResponseEntity.ok(ordersService.listOrders(userId).map { it.filterVisible(visibleFields) })
        } catch (e: OpaUnavailableException) {
            ResponseEntity.status(503).body(mapOf("error" to e.message))
        }
    }

    @PostMapping("/orders")
    fun createOrder(
        @RequestHeader("x-user-id", required = false) userId: String?,
        @RequestHeader("x-employer-id", required = false) employerId: String?,
        @RequestHeader("x-visible-fields", required = false) visibleFields: String?,
        @RequestBody body: Map<String, Any>
    ): ResponseEntity<*> {
        userId ?: return ResponseEntity.status(403).body(mapOf("error" to "no identity from the proxy"))
        val item = body["item"] as? String
            ?: return ResponseEntity.badRequest().body(mapOf("error" to "item required"))
        val price = (body["price"] as? Number)?.toDouble() ?: 0.0
        val order = ordersService.createOrder(item, price, userId, employerId ?: "")
        return ResponseEntity.status(201).body(order.filterVisible(visibleFields))
    }

    @GetMapping("/orders/{id}")
    fun getOrder(
        @PathVariable id: Long,
        @RequestHeader("x-user-id", required = false) userId: String?,
        @RequestHeader("x-visible-fields", required = false) visibleFields: String?
    ): ResponseEntity<*> {
        userId ?: return ResponseEntity.status(403).body(mapOf("error" to "no identity from the proxy"))
        return try {
            val order = ordersService.getOrder(id, userId)
                ?: return ResponseEntity.status(404).body(mapOf("error" to "not found"))
            ResponseEntity.ok(order.filterVisible(visibleFields))
        } catch (e: OpaUnavailableException) {
            ResponseEntity.status(503).body(mapOf("error" to e.message))
        }
    }

    @DeleteMapping("/orders/{id}")
    fun deleteOrder(
        @PathVariable id: Long,
        @RequestHeader("x-user-id", required = false) userId: String?
    ): ResponseEntity<*> {
        userId ?: return ResponseEntity.status(403).body(mapOf("error" to "no identity from the proxy"))
        return try {
            val deletedId = ordersService.deleteOrder(id, userId)
                ?: return ResponseEntity.status(404).body(mapOf("error" to "not found"))
            ResponseEntity.ok(mapOf("deleted" to deletedId))
        } catch (e: OpaUnavailableException) {
            ResponseEntity.status(503).body(mapOf("error" to e.message))
        }
    }
}
