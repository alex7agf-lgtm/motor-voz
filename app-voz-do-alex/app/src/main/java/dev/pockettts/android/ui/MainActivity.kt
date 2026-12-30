package dev.pockettts.android.ui

import android.os.Bundle
import android.speech.tts.TextToSpeech
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.RecordVoiceOver
import androidx.compose.material.icons.filled.Download
import androidx.compose.material.icons.filled.GraphicEq
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import dev.pockettts.android.PocketApp

private enum class Tab(val label: String, val icon: ImageVector) {
    SPEAK("Falar", Icons.Default.GraphicEq),
    VOICES("Vozes", Icons.Default.RecordVoiceOver),
    MODELS("Modelos", Icons.Default.Download),
    SETTINGS("Ajustes", Icons.Default.Settings),
}

class MainActivity : ComponentActivity() {
    @OptIn(ExperimentalMaterial3Api::class)
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val app = application as PocketApp
        val start = when {
            intent?.action == TextToSpeech.Engine.ACTION_INSTALL_TTS_DATA || app.models.installed().isEmpty() -> Tab.MODELS
            intent?.action == null -> Tab.SETTINGS // opened from the engine's settings gear
            else -> Tab.SPEAK
        }
        setContent {
            PocketTheme {
                var tab by rememberSaveable { mutableIntStateOf(start.ordinal) }
                Scaffold(
                    topBar = { TopAppBar(title = { Text("Voz do Alex · ${Tab.entries[tab].label}") }) },
                    bottomBar = {
                        NavigationBar {
                            Tab.entries.forEach { t ->
                                NavigationBarItem(
                                    selected = tab == t.ordinal, onClick = { tab = t.ordinal },
                                    icon = { Icon(t.icon, contentDescription = null) }, label = { Text(t.label) },
                                )
                            }
                        }
                    },
                ) { pad ->
                    Box(Modifier.padding(pad)) {
                        when (Tab.entries[tab]) {
                            Tab.SPEAK -> SpeakScreen(app) { tab = Tab.MODELS.ordinal }
                            Tab.VOICES -> VoicesScreen(app) { tab = Tab.MODELS.ordinal }
                            Tab.MODELS -> ModelsScreen(app)
                            Tab.SETTINGS -> SettingsScreen(app)
                        }
                    }
                }
            }
        }
    }
}
