package calc

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test

class FailingTest {
    @Test
    fun `sum is wrong`() {
        assertEquals(7, sum(listOf(1, 2, 3)))
    }
}
