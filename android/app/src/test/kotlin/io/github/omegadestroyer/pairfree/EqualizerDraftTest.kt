package io.github.omegadestroyer.pairfree

import io.github.omegadestroyer.pairfree.eq.BandEqTarget
import io.github.omegadestroyer.pairfree.eq.Equalizer
import io.github.omegadestroyer.pairfree.eq.EqProfile
import io.github.omegadestroyer.pairfree.eq.TextStore
import io.github.omegadestroyer.pairfree.protocol.EqBand
import io.github.omegadestroyer.pairfree.protocol.EqLayout
import io.github.omegadestroyer.pairfree.protocol.EqPreset
import io.github.omegadestroyer.pairfree.protocol.Models
import io.github.omegadestroyer.pairfree.protocol.SoundpeatsBandEq
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test

/** Edits made on Stock (or a saved profile) are kept when switching to another preset and back. */
class EqualizerDraftTest {
    private class MapStore(val map: MutableMap<String, String> = mutableMapOf()) : TextStore {
        override fun get(key: String) = map[key]
        override fun put(key: String, value: String) { map[key] = value }
    }

    private val model = Models.ALL.first { it.eq != null }
    private val bands = listOf(EqBand(100, 1.0, 0.0), EqBand(1000, 1.0, 0.0), EqBand(8000, 1.0, 0.0))
    private val layout = EqLayout(
        command = 0x0E01, masterGainDb = 0.0, userRangeDb = 6,
        bands = bands,
        presets = listOf(EqPreset("Bass", bands.map { it.copy(gainDb = 2.0) })),
    )
    private val target = BandEqTarget(SoundpeatsBandEq(layout))

    private fun open(store: TextStore = MapStore()) = Equalizer(store, CoroutineScope(Dispatchers.Unconfined), {}).also {
        it.open("aa", model, layout, target)
    }

    private fun Equalizer.now() = state.value!!
    private fun Equalizer.stock() = now().profiles.first { it.id == EqProfile.STOCK }
    private fun Equalizer.bass() = now().profiles.first { it.id == EqProfile.PRESET + "Bass" }

    @Test
    fun editsOnStockComeBackAfterAnotherPreset() {
        val eq = open()
        eq.select(eq.stock())
        eq.setGain(0, 4.0)
        eq.setGain(2, -3.0)
        assertEquals(listOf(4.0, 0.0, -3.0), eq.now().setting.gains)
        eq.select(eq.bass())
        eq.select(eq.stock())
        assertEquals(listOf(4.0, 0.0, -3.0), eq.now().setting.gains)
        // Tapping Stock again while it is the basis goes back to its stored (flat) gains.
        eq.select(eq.stock())
        assertEquals(List(3) { 0.0 }, eq.now().setting.gains)
    }

    @Test
    fun editsOnStockSurviveARestartWhileOnAnotherPreset() {
        val store = MapStore()
        val eq = open(store)
        eq.select(eq.stock())
        eq.setGain(1, 5.0)
        eq.select(eq.bass())
        val again = open(store)
        again.select(again.stock())
        assertEquals(listOf(0.0, 5.0, 0.0), again.now().setting.gains)
    }

    @Test
    fun editsOnASavedProfileComeBackAfterAnotherPreset() {
        val eq = open()
        eq.select(eq.stock())
        eq.setGain(0, 1.0)
        eq.save("Mine")
        eq.setGain(0, 3.0)
        eq.select(eq.bass())
        val mine = eq.now().profiles.first { it.name == "Mine" }
        eq.select(mine)
        assertEquals(listOf(3.0, 0.0, 0.0), eq.now().setting.gains)
        // Tapping it again returns to the saved gains.
        eq.select(mine)
        assertEquals(listOf(1.0, 0.0, 0.0), eq.now().setting.gains)
    }
}
