package fr.niakimbo.verso.generateur

import fr.niakimbo.verso.matrix.MatrixFrame
import fr.niakimbo.verso.modele.Modele
import fr.niakimbo.verso.reglage.EntreeCatalogue
import fr.niakimbo.verso.reglage.Personnalisation
import fr.niakimbo.verso.reglage.Reglage
import fr.niakimbo.verso.reglage.VersionModele
import kotlin.math.roundToInt
import kotlin.math.roundToLong

/**
 * « MountAIn » : lever des deux montagnes du logo, reflet + étoile au sommet, le logo devient
 * la 1re lettre et « MountAIn » défile, puis retour du logo en scintillement et fondu final.
 * Images calculées par outils/gen_mountain.py (MountainImages.kt). Réglage : pause avant de rejouer.
 */
object Mountain {
    private val PAUSE = Reglage.Curseur(
        cle = "v1.pause", titre = "Pause avant de rejouer",
        description = "Temps matrice éteinte entre deux passages. 0 = enchaîne direct.",
        min = 0f, max = 30f, defaut = 2f, crans = 29,
        format = { if (it < 0.5f) "Aucune" else "${it.roundToInt()} s" },
    )

    private val images: List<Pair<MatrixFrame, Long>> by lazy {
        MountainImages.IMAGES.map { ligne ->
            val (ms, hex) = ligne.split(':')
            MatrixFrame(IntArray(MatrixFrame.SIZE) { hex.substring(2 * it, 2 * it + 2).toInt(16) }) to ms.toLong()
        }
    }

    private val v1 = VersionModele(
        id = "v1", nom = "V1",
        description = "Les montagnes se lèvent, le nom défile, le logo revient.",
        reglages = listOf(PAUSE),
    ) { v ->
        // La vitesse commune divise toutes les durées : on compense pour que la pause reste exacte.
        val vitesse = v.f(Personnalisation.VITESSE)
        val pauseMs = (v.f(PAUSE) * 1000).roundToLong()
        val corps = images.map { (f, ms) -> Modele.Image(f, ms) }
        val pause = if (pauseMs >= Modele.MIN_DUREE_MS) {
            listOf(Modele.Image(MatrixFrame.blank(), (pauseMs * vitesse).roundToLong()))
        } else emptyList()
        Modele(id = "mountain", nom = "MountAIn", type = Modele.Type.ANIME, images = corps + pause)
    }

    val entree = EntreeCatalogue("mountain", "MountAIn", listOf(v1), categorie = "Formes")
}
