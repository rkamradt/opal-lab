package com.example.orders.service

import com.example.orders.model.Order
import org.springframework.jdbc.core.JdbcTemplate
import org.springframework.jdbc.core.RowMapper
import org.springframework.jdbc.support.GeneratedKeyHolder
import org.springframework.stereotype.Service

@Service
class OrdersService(
    private val jdbcTemplate: JdbcTemplate,
    private val opaService: OpaService
) {
    private val orderRowMapper = RowMapper<Order> { rs, _ ->
        Order(
            id = rs.getLong("id"),
            item = rs.getString("item"),
            status = rs.getString("status"),
            price = rs.getDouble("price"),
            createdBy = rs.getString("created_by"),
            employerId = rs.getString("employer_id")
        )
    }

    fun listOrders(userId: String): List<Order> {
        val filter = opaService.getRowFilter(userId)
        return jdbcTemplate.query(
            "SELECT id, item, status, price, created_by, employer_id FROM orders WHERE $filter ORDER BY id",
            orderRowMapper
        )
    }

    fun getOrder(id: Long, userId: String): Order? {
        val filter = opaService.getRowFilter(userId)
        return jdbcTemplate.query(
            "SELECT id, item, status, price, created_by, employer_id FROM orders WHERE $filter AND id = ?",
            orderRowMapper, id
        ).firstOrNull()
    }

    fun createOrder(item: String, price: Double, userId: String, employerId: String): Order {
        val keyHolder = GeneratedKeyHolder()
        jdbcTemplate.update({ conn ->
            conn.prepareStatement(
                "INSERT INTO orders (item, status, price, created_by, employer_id) VALUES (?, 'open', ?, ?, ?)",
                arrayOf("id")
            ).apply {
                setString(1, item)
                setDouble(2, price)
                setString(3, userId)
                setString(4, employerId)
            }
        }, keyHolder)
        return Order(keyHolder.key!!.toLong(), item, "open", price, userId, employerId)
    }

    fun deleteOrder(id: Long, userId: String): Long? {
        val filter = opaService.getRowFilter(userId)
        val rows = jdbcTemplate.query(
            "SELECT id FROM orders WHERE $filter AND id = ?",
            { rs, _ -> rs.getLong("id") }, id
        )
        if (rows.isEmpty()) return null
        jdbcTemplate.update("DELETE FROM orders WHERE $filter AND id = ?", id)
        return rows[0]
    }
}
