package calc

/** Sums [values]; an empty list sums to zero. */
fun sum(values: List<Int>): Int = values.fold(0) { total, value -> total + value }
