package com.example.secretmemo.ui

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.example.secretmemo.R

/**
 * L26: Compose の testTag は文字列として残る。
 */
@Composable
fun MemoScreen(runDemo: () -> List<String>, callByReflection: () -> String) {
    var results by remember { mutableStateOf(emptyList<String>()) }
    MaterialTheme {
        Column(Modifier.padding(16.dp).verticalScroll(rememberScrollState())) {
            Button(onClick = { results = runDemo() }, modifier = Modifier.testTag("run_all_leak_cases_button")) {
                Text(stringResource(R.string.run_demo))
            }
            Button(onClick = { results = results + "R01 ${callByReflection()}" }, modifier = Modifier.testTag("call_by_reflection_button")) {
                Text("リフレクションで呼ぶ（R8 で壊れる）")
            }
            results.forEach { Text(it) }
        }
    }
}
