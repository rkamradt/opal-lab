package com.example.orders.model

data class Order(
    val id: Long,
    val item: String,
    val status: String,
    val price: Double,
    val createdBy: String,
    val employerId: String
) {
    fun toMap(): Map<String, Any> = mapOf(
        "id" to id,
        "item" to item,
        "status" to status,
        "price" to price,
        "created_by" to createdBy,
        "employer_id" to employerId
    )

    fun filterVisible(visibleFields: String?): Map<String, Any> {
        if (visibleFields.isNullOrBlank()) return toMap()
        val fields = visibleFields.split(",").map { it.trim() }.toSet()
        return toMap().filterKeys { it in fields }
    }
}
