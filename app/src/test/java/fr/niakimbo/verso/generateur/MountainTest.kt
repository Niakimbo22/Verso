package fr.niakimbo.verso.generateur

import fr.niakimbo.verso.matrix.MatrixFrame
import fr.niakimbo.verso.reglage.Valeurs
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class MountainTest {
    private val version = Mountain.entree.parDefaut
    private fun modele(vararg v: Pair<String, Any>) = version.construire(Valeurs(v.toMap()))

    @Test
    fun animationComplete() {
        val m = modele("v1.pause" to 0f)
        assertEquals(MountainImages.IMAGES.size, m.images.size)
        assertTrue(m.images.sumOf { it.dureeMs } in 15000L..16500L)
        // Commence et finit éteinte : la boucle s'enchaîne sans saut.
        assertEquals(0, m.images.first().frame.litCount)
        assertEquals(0, m.images.last().frame.litCount)
    }

    @Test
    fun imagesValides() {
        MountainImages.IMAGES.forEach { ligne ->
            val (ms, hex) = ligne.split(':')
            assertTrue(ms.toLong() >= 40L)
            assertEquals(MatrixFrame.SIZE * 2, hex.length)
        }
    }

    @Test
    fun pause() {
        val m = modele("v1.pause" to 5f)
        assertEquals(5000L, m.images.last().dureeMs)
        assertEquals(0, m.images.last().frame.litCount)
    }
}
