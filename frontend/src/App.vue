```vue
<script setup>
import { ref, computed } from 'vue'

const code = ref(`def calculate_sum(a, b):
    return a + b

print(calculate_sum(5, 3))`)

const activeTab = ref('editor')
const message = ref('Ready to assess your code')
const result = ref(null)
const historyItems = ref([])
const loading = ref(false)

const API_URL = 'http://127.0.0.1:8000'

const lineCount = computed(() => code.value.split('\n').length)

const syntaxValid = computed(() => {
  if (!result.value) return null

  if (result.value.syntax?.syntax_valid !== undefined) {
    return result.value.syntax.syntax_valid
  }

  if (result.value.syntax_valid !== undefined) {
    return result.value.syntax_valid
  }

  return null
})

const executionPassed = computed(() => {
  const execution = result.value?.execution

  if (!execution) return null

  return execution.exit_code === 0 && !execution.timed_out
})

const styleIssues = computed(() => {
  const issues = result.value?.style?.issues
  return Array.isArray(issues) ? issues : []
})

const qualityIssues = computed(() => {
  const issues = result.value?.quality?.quality_issues
  return Array.isArray(issues) ? issues : []
})


const feedbackItems = computed(() => {
  const feedback = result.value?.feedback

  if (Array.isArray(feedback)) return feedback

  if (Array.isArray(feedback?.feedback)) {
    return feedback.feedback
  }

  return []
})

function translateIssueMessage(message) {
  if (typeof message !== 'string') return message ?? ''

  const translations = {
    'Missing module docstring':
      'Отсутствует документирующая строка модуля (docstring).',

    'Missing function or method docstring':
      'Отсутствует документирующая строка функции или метода (docstring).',

    'expected 2 blank lines after class or function definition, found 1':
      'После определения класса или функции найдена 1 пустая строка вместо 2.',
  }

  return translations[message] || message
}

const feedbackGenerator = computed(() => {
  const generator = result.value?.feedback?.generator

  if (typeof generator !== 'string' || !generator) {
    return {
      label: 'Источник не указан',
      mode: 'unknown',
    }
  }

  if (generator.startsWith('ollama:')) {
    const model = generator.slice('ollama:'.length)

    return {
      label: `ИИ-модель: ${model} (Ollama)`,
      mode: 'ai',
    }
  }

  if (generator === 'rule_based_fallback') {
    return {
      label: 'Резервный режим: правила и статический анализ',
      mode: 'fallback',
    }
  }

  return {
    label: `Источник: ${generator}`,
    mode: 'unknown',
  }
})

const complexityItems = computed(() => {
  const items = result.value?.complexity?.complexity
  return Array.isArray(items) ? items : []
})

const functionCount = computed(() => {
  return result.value?.complexity?.function_count ?? 0
})

const reportHasDetails = computed(() => {
  if (!result.value) return false

  return [
    'execution',
    'style',
    'quality',
    'complexity',
    'feedback',
  ].some((key) => result.value[key] !== undefined)
})

function getStatusClass(value) {
  if (value === true) return 'status-good'
  if (value === false) return 'status-bad'

  if (
    ['completed', 'passed', 'success', 'ok', 'received'].includes(
      String(value ?? '').toLowerCase()
    )
  ) {
    return 'status-good'
  }

  if (
    ['failed', 'error', 'invalid', 'unsupported'].includes(
      String(value ?? '').toLowerCase()
    )
  ) {
    return 'status-bad'
  }

  return 'status-neutral'
}

function formatDate(value) {
  if (!value) return 'Date unavailable'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return value

  return date.toLocaleString()
}

function formatJson(value) {
  return JSON.stringify(value, null, 2)
}

function normalizePreview(data) {
  return {
    ...data,

    syntax: {
      syntax_valid: data.syntax_valid ?? null,
      message: data.message ?? '',
      error: data.error ?? null,
    },

    style: {
      style_valid: data.style_valid ?? null,
      issues: data.style_issues ?? [],
    },

    quality: {
      quality_valid: data.quality_valid ?? null,
      quality_issues: data.quality_issues ?? [],
    },

    complexity: {
      complexity: data.complexity ?? [],
      function_count: data.function_count ?? 0,
    },

    feedback: data.feedback ?? null,
  }
}

async function sendRequest(endpoint, body = null) {
  loading.value = true
  message.value = 'Processing...'

  try {
    const options = body
      ? {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(body),
        }
      : {}

    const response = await fetch(`${API_URL}${endpoint}`, options)

    const data = await response.json().catch(() => ({}))

    if (!response.ok) {
      throw new Error(
        typeof data.detail === 'string'
          ? data.detail
          : JSON.stringify(data.detail ?? data)
      )
    }

    if (endpoint.includes('/submissions?')) {
      historyItems.value = Array.isArray(data)
        ? data
        : Array.isArray(data.items)
          ? data.items
          : Array.isArray(data.submissions)
            ? data.submissions
            : []

      message.value =
        `History loaded: ${historyItems.value.length} submissions`

      activeTab.value = 'history'
    } else {
      if (endpoint.includes('/preview')) {
        result.value = normalizePreview(data)
      } else {
        result.value = data
      }

      message.value = 'Request completed successfully'
      activeTab.value = 'results'
    }

    return data
  } catch (error) {
    message.value =
      `Error: ${error.message}. Check that the backend is running.`

    return null
  } finally {
    loading.value = false
  }
}

function getCodeForSubmission() {
  const source = code.value.replace(/\r\n/g, '\n')

  return source.endsWith('\n') ? source : `${source}\n`
}

function previewCode() {
  return sendRequest('/api/v1/submissions/preview', {
    code: getCodeForSubmission(),
    language: 'python',
  })
}

function assessCode() {
  return sendRequest('/api/v1/submissions/assess', {
    code: getCodeForSubmission(),
    language: 'python',
  })
}

async function loadHistory() {
  await sendRequest('/api/v1/submissions?limit=10&offset=0')
}

function openHistoryItem(item) {
  const savedResult =
    item.result && typeof item.result === 'object'
      ? item.result
      : {}

  result.value = {
    ...savedResult,
    id: item.id,
    submission_id: item.id,
    status: savedResult.status ?? item.status ?? 'completed',
    code: item.code ?? savedResult.code ?? '',
    line_count:
      savedResult.line_count ??
      (item.code ? item.code.split('\n').length : 0),
  }

  activeTab.value = 'results'
  message.value = `Viewing saved submission #${item.id}`
}
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-icon">IA</div>
        <div>
          <h2>Intelligent</h2>
          <span>Assessment System</span>
        </div>
      </div>

      <p class="menu-label">WORKSPACE</p>

      <button
        class="nav-item"
        :class="{ active: activeTab === 'editor' }"
        @click="activeTab = 'editor'"
      >
        <span>⌘</span>
        Code Editor
      </button>

      <button
        class="nav-item"
        :class="{ active: activeTab === 'results' }"
        @click="activeTab = 'results'"
      >
        <span>◈</span>
        Assessment Results
      </button>

      <button
        class="nav-item"
        :class="{ active: activeTab === 'history' }"
        :disabled="loading"
        @click="loadHistory"
      >
        <span>◷</span>
        Submission History
      </button>

      <div class="sidebar-bottom">
        <div class="status-dot"></div>
        <div>
          <strong>Python Assessment</strong>
          <p>Automated code analysis</p>
        </div>
      </div>
    </aside>

    <main class="main-content">
      <header class="topbar">
        <div>
          <p class="eyebrow">DEVELOPER WORKSPACE</p>
          <h1>
            {{
              activeTab === 'editor'
                ? 'Code Editor'
                : activeTab === 'results'
                  ? 'Assessment Results'
                  : 'Submission History'
            }}
          </h1>
        </div>

        <div class="user-badge">
          <div class="avatar">S</div>
          <div>
            <strong>Student Workspace</strong>
            <span>Python · v1.0</span>
          </div>
        </div>
      </header>

      <div class="status-banner">
        <span class="status-indicator"></span>
        {{ message }}
      </div>

      <!-- CODE EDITOR -->
      <section v-if="activeTab === 'editor'" class="workspace">
        <div class="section-heading">
          <div>
            <h2>Submit your code</h2>
            <p>Analyze, validate and assess your Python assignment.</p>
          </div>

          <span class="language-badge">● Python 3</span>
        </div>

        <div class="editor-card">
          <div class="editor-toolbar">
            <div class="file-name">
              <span>PY</span>
              solution.py
            </div>

            <span class="editor-label">Python source</span>
          </div>

          <textarea
            v-model="code"
            class="code-editor"
            spellcheck="false"
            aria-label="Python code editor"
            placeholder="Write your Python code here..."
          ></textarea>

          <div class="editor-footer">
            <span>{{ lineCount }} lines</span>
            <span>{{ code.length }} characters</span>
          </div>
        </div>

        <div class="action-row">
          <button
            class="secondary-button"
            :disabled="loading || !code.trim()"
            @click="previewCode"
          >
            {{ loading ? 'Processing...' : 'Check code' }}
          </button>

          <button
            class="primary-button"
            :disabled="loading || !code.trim()"
            @click="assessCode"
          >
            {{ loading ? 'Processing...' : 'Assess submission →' }}
          </button>
        </div>

        <div class="info-card">
          <div class="info-icon">i</div>

          <div>
            <strong>How assessment works</strong>
            <p>
              Check syntax, execution, code style, quality and complexity.
              Full assessment also saves the result to submission history.
            </p>
          </div>
        </div>
      </section>

      <!-- ASSESSMENT RESULTS -->
      <section v-else-if="activeTab === 'results'" class="workspace">
        <div class="section-heading">
          <div>
            <h2>
              {{
                result?.submission_id
                  ? 'Full assessment report'
                  : 'Preview report'
              }}
            </h2>

            <p>Detailed feedback on your Python submission.</p>
          </div>

          <button
            class="secondary-button"
            @click="activeTab = 'editor'"
          >
            Back to editor
          </button>
        </div>

        <div
          v-if="result && !Array.isArray(result)"
          class="results-grid"
        >
          <div class="metric-card">
            <span>Overall status</span>
            <strong :class="getStatusClass(result.status)">
              {{ result.status ?? 'N/A' }}
            </strong>
          </div>

          <div class="metric-card">
            <span>Syntax</span>
            <strong :class="getStatusClass(syntaxValid)">
              {{
                syntaxValid === null
                  ? 'N/A'
                  : syntaxValid
                    ? 'Valid'
                    : 'Invalid'
              }}
            </strong>
          </div>

          <div class="metric-card">
            <span>Execution</span>
            <strong :class="getStatusClass(executionPassed)">
              {{
                executionPassed === null
                  ? 'N/A'
                  : executionPassed
                    ? 'Passed'
                    : 'Failed'
              }}
            </strong>
          </div>

          <div class="metric-card">
            <span>Submission ID</span>
            <strong>
              {{ result.submission_id ?? result.id ?? 'N/A' }}
            </strong>
          </div>

          <div class="metric-card">
            <span>Code lines</span>
            <strong>
              {{
                result.line_count ??
                (result.code
                  ? result.code.split('\n').length
                  : lineCount)
              }}
            </strong>
          </div>

          <div class="metric-card">
            <span>Functions detected</span>
            <strong>
              {{ result.complexity?.function_count ?? 'N/A' }}
            </strong>
          </div>
        </div>

        <!-- Syntax -->
        <div v-if="result?.syntax" class="report-card">
          <div class="report-heading">
            <h3>Syntax analysis</h3>

            <span
              :class="[
                'result-pill',
                getStatusClass(syntaxValid),
              ]"
            >
              {{
                syntaxValid === null
                  ? 'Unknown'
                  : syntaxValid
                    ? 'Passed'
                    : 'Needs attention'
              }}
            </span>
          </div>

          <p v-if="result.syntax.message">
            {{ result.syntax.message }}
          </p>

          <p v-else-if="result.syntax.error">
            {{
              result.syntax.error.message ??
              result.syntax.error
            }}

            <span v-if="result.syntax.error.line">
              (line {{ result.syntax.error.line
              }}<template v-if="result.syntax.error.column">
                , column {{ result.syntax.error.column }}
              </template>)
            </span>
          </p>

          <p v-else class="muted-text">
            {{
              syntaxValid
                ? 'No syntax errors detected.'
                : 'No additional syntax details were returned.'
            }}
          </p>
        </div>

        <!-- Execution -->
        <div v-if="result?.execution" class="report-card">
          <div class="report-heading">
            <h3>Execution results</h3>

            <span
              :class="[
                'result-pill',
                getStatusClass(executionPassed),
              ]"
            >
              {{
                executionPassed === null
                  ? 'Unknown'
                  : executionPassed
                    ? 'Passed'
                    : 'Failed'
              }}
            </span>
          </div>

          <p>
            <strong>Exit code:</strong>
            {{ result.execution.exit_code ?? 'N/A' }}
          </p>

          <p>
            <strong>Timed out:</strong>
            {{ result.execution.timed_out ? 'Yes' : 'No' }}
          </p>

          <div v-if="result.execution.stdout" class="output-block">
            <h4>Standard output</h4>
            <pre>{{ result.execution.stdout }}</pre>
          </div>

          <div v-if="result.execution.stderr" class="output-block">
            <h4>Error output</h4>
            <pre>{{ result.execution.stderr }}</pre>
          </div>

          <p
            v-if="!result.execution.stdout && !result.execution.stderr"
            class="muted-text"
          >
            No output was returned by the execution environment.
          </p>
        </div>

        <!-- Code style -->
        <div v-if="result?.style" class="report-card">
          <div class="report-heading">
            <h3>Code style</h3>

            <span
              :class="[
                'result-pill',
                getStatusClass(result.style.style_valid),
              ]"
            >
              {{
                result.style.style_valid
                  ? 'Passed'
                  : 'Needs improvement'
              }}
            </span>
          </div>

          <p>
            {{ styleIssues.length }} style issue(s) reported.
          </p>

          <ul v-if="styleIssues.length" class="issue-list">
            <li
              v-for="(issue, index) in styleIssues"
              :key="index"
            >
              {{ typeof issue === 'string' ? issue : JSON.stringify(issue) }}
            </li>
          </ul>

          <p v-else class="muted-text">
            No style issues reported.
          </p>
        </div>

        <!-- Code quality -->
        <div v-if="result?.quality" class="report-card">
          <div class="report-heading">
            <h3>Code quality</h3>

            <span
              :class="[
                'result-pill',
                getStatusClass(result.quality.quality_valid),
              ]"
            >
              {{
                result.quality.quality_valid
                  ? 'Passed'
                  : 'Needs improvement'
              }}
            </span>
          </div>

          <p>
            {{ qualityIssues.length }} quality issue(s) reported.
          </p>

          <ul v-if="qualityIssues.length" class="issue-list">
            <li
              v-for="(issue, index) in qualityIssues"
              :key="index"
            >
              <div>
                <strong>{{ issue.type ?? 'Issue' }}</strong>

                <span v-if="issue.symbol" class="issue-symbol">
                  · {{ issue.symbol }}
                </span>
              </div>

              <p>
                <strong>Line:</strong> {{ issue.line ?? 'N/A' }},
                <strong>Column:</strong> {{ issue.column ?? 'N/A' }}
              </p>

              <p>{{ issue.message ?? JSON.stringify(issue) }}</p>
            </li>
          </ul>

          <p v-else class="muted-text">
            No quality issues reported.
          </p>
        </div>

        <!-- Complexity -->
        <div v-if="result?.complexity" class="report-card">
          <h3>Complexity analysis</h3>

          <div class="complexity-summary">
            <div>
              <span>Functions detected</span>
              <strong>{{ functionCount }}</strong>
            </div>

            <div>
              <span>Complexity entries</span>
              <strong>{{ complexityItems.length }}</strong>
            </div>
          </div>

          <div v-if="complexityItems.length" class="output-block">
            <pre>{{ formatJson(complexityItems) }}</pre>
          </div>

          <p v-else class="muted-text">
            No function complexity metrics were returned.
            This may mean the code contains no functions recognized
            by the analyzer.
          </p>
        </div>

        <!-- Feedback and recommendations -->
        <div v-if="feedbackItems.length" class="report-card">
          <div class="report-heading">
            <h3>Feedback and recommendations</h3>

            <span class="result-pill status-neutral">
              {{ feedbackItems.length }}
              {{ feedbackItems.length === 1 ? 'issue' : 'issues' }}
            </span>
          </div>
                    <div
            class="feedback-source"
            :class="`feedback-source--${feedbackGenerator.mode}`"
          >
            <strong>Источник рекомендаций:</strong>
            {{ feedbackGenerator.label }}
          </div>
          <p>
            Explanations and suggestions for improving your code.
          </p>

          <ul class="issue-list feedback-list">
            <li
              v-for="(item, index) in feedbackItems"
              :key="`${item.category ?? 'feedback'}-${index}`"
            >
              <div class="report-heading">
                <strong>{{ item.category ?? 'Code issue' }}</strong>

                <span
                  :class="[
                    'result-pill',
                    item.severity === 'error'
                      ? 'status-bad'
                      : 'status-neutral',
                  ]"
                >
                  {{ item.severity ?? 'info' }}
                </span>
              </div>

           
<p v-if="item.code">
  <strong>Код правила:</strong> {{ item.code }}
</p>

<p v-if="item.line">
  <strong>Строка:</strong> {{ item.line }}
</p>

<p v-if="item.message">
  <strong>Обнаружено:</strong>
{{ translateIssueMessage(item.message) }}
</p>

<p v-if="item.explanation">
  <strong>Объяснение:</strong>
  {{ item.explanation }}
</p>

<p v-if="item.suggestion">
  <strong>Рекомендация:</strong>
  {{ item.suggestion }}
</p>

            </li>
          </ul>
        </div>

        <div
          v-if="result && !reportHasDetails"
          class="report-card"
        >
          <h3>Additional analysis</h3>

          <p>
            The server did not return detailed execution, style,
            quality, complexity or feedback fields for this response.
          </p>
        </div>

        <!-- Technical JSON -->
        <div v-if="result" class="report-card">
          <details>
            <summary>Show full technical JSON</summary>
            <pre>{{ formatJson(result) }}</pre>
          </details>
        </div>

        <div v-if="!result" class="empty-state">
          <div class="empty-icon">◈</div>
          <h3>No assessment results yet</h3>
          <p>
            Return to the editor and submit your code for analysis.
          </p>

          <button
            class="primary-button"
            @click="activeTab = 'editor'"
          >
            Open editor
          </button>
        </div>
      </section>

      <!-- SUBMISSION HISTORY -->
      <section v-else class="workspace">
        <div class="section-heading">
          <div>
            <h2>Recent submissions</h2>
            <p>Your latest saved assessments from PostgreSQL.</p>
          </div>

          <button
            class="secondary-button"
            :disabled="loading"
            @click="loadHistory"
          >
            Refresh history
          </button>
        </div>

        <div v-if="historyItems.length" class="history-list">
          <article
            v-for="item in historyItems"
            :key="item.id"
            class="history-item"
          >
            <div class="history-icon">PY</div>

            <div class="history-details">
              <strong>Submission #{{ item.id }}</strong>

              <span>
                {{ item.language ?? 'Python' }}
                · {{ formatDate(item.created_at) }}
              </span>

              <code>{{ item.code }}</code>
            </div>

            <div class="history-actions">
              <span class="history-status">
                {{ item.status ?? 'Saved' }}
              </span>

              <button
                class="secondary-button"
                @click="openHistoryItem(item)"
              >
                View record
              </button>
            </div>
          </article>
        </div>

        <div v-else class="empty-state">
          <div class="empty-icon">◷</div>
          <h3>No history to display</h3>
          <p>
            Load history or submit a new assignment to get started.
          </p>

          <button
            class="primary-button"
            :disabled="loading"
            @click="loadHistory"
          >
            Load history
          </button>
        </div>
      </section>

      <footer class="page-footer">
        <span>Intelligent Assessment System</span>
        <span>Automated assessment · Python</span>
      </footer>
    </main>
  </div>
</template>
```