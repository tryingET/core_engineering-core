// expect: build warnings found and -Werror specified
package calc

@Deprecated("use sum")
fun oldSum(values: List<Int>): Int = sum(values)

fun warns(): Int = oldSum(listOf(1))
