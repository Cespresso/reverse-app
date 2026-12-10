package com.example.secretmemo

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.lifecycle.lifecycleScope
import com.example.secretmemo.ui.MemoScreen
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MemoScreen(
                runDemo = {
                    val results = DemoCases.runAll(this).toMutableList()
                    lifecycleScope.launch { results += "L25 synced=${DemoCases.runSync()}" }
                    results
                },
                callByReflection = { DemoCases.callByReflection() },
            )
        }
    }
}
