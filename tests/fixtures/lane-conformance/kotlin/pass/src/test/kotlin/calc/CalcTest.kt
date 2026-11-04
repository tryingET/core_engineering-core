package calc

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test

class CalcTest {
    @Test
    fun `sums a list`() {
        assertEquals(6, sum(listOf(1, 2, 3)))
    }

    @Test
    fun `an empty list sums to zero`() {
        assertEquals(0, sum(emptyList()))
    }
}
