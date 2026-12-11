// ProofPath 最薄前端页（task-06）——一个文件讲完全流程，Zoey 读得懂是第一优先级。
// 全流程：贴 JD 发号 → AI 拆解草稿 → 勾选驳回+确认 → 读正式清单 → 建任务/删任务 → 交作业 → AI 评分。
// 约定：fetch 全走 /api 前缀，由 vite.config.ts 的代理转发给后端（无 CORS）。
// 每一步都把「发出的请求+收到的回复」留在页面下方（操作留痕，教学友好）。

import { useState } from 'react'
import './App.css'

// ---------- 小工具 ----------

type Json = Record<string, unknown>

// 发请求 + 把回复原样留痕。报错不吞：statusText/detail 都返回给页面显示。
async function api(method: string, path: string, body?: Json): Promise<{ status: number; data: Json | string }> {
  const res = await fetch('/api' + path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  const text = await res.text()
  let data: Json | string
  try {
    data = JSON.parse(text) as Json
  } catch {
    data = text
  }
  return { status: res.status, data }
}

// 从 FastAPI 的报错体里抠出人话（{detail: "..."}），正常回复原样返回
function detailOf(data: Json | string): string {
  if (typeof data === 'string') return data
  if (typeof data.detail === 'string') return data.detail
  return JSON.stringify(data)
}

interface LogLine {
  req: string
  status: number
  resp: string
}

// ---------- 类型：后端返回的东西长什么样 ----------

interface RequirementItem {
  id: string
  description: string
  evidence: string
  evidence_found?: boolean
}

interface TaskItem {
  id: string
  requirement_id: string
  title: string
  created_at: string
}

// task-09/10/11：提交（S 号）与评分（G 号）——多次提交+反复评分=进步曲线的原料
interface GradeItem {
  id: string
  criterion: string
  max_score: number
  score: number
  comment: string
}

interface Grade {
  id: string
  graded_at: string
  rubric: GradeItem[]
  total_score: number
  max_total: number
  summary: string
}

interface SubmissionItem {
  id: string
  created_at: string
  content: string
  grades?: Grade[]
}

// task-12：进步轨迹点（每份提交的最新定稿分）
interface ProgressPoint {
  sub_id: string
  total_score: number
  max_total: number
  graded_at: string
  summary: string
  diff?: number
  diff_label?: string
}

// ---------- 页面 ----------

function App() {
  const [health, setHealth] = useState<string>('还没问')
  const [jdText, setJdText] = useState('')
  const [jdId, setJdId] = useState<number | null>(null)
  const [draft, setDraft] = useState<RequirementItem[]>([])
  const [rejected, setRejected] = useState<string[]>([])
  const [confirmed, setConfirmed] = useState<RequirementItem[]>([])
  const [taskTitle, setTaskTitle] = useState('')
  const [taskReqId, setTaskReqId] = useState('')
  const [taskDesc, setTaskDesc] = useState('')
  const [drafting, setDrafting] = useState(false) // AI 起草进行中（要等 GLM 几秒，按钮转圈防连点）
  const [tasks, setTasks] = useState<TaskItem[]>([])
  const [rejectNotice, setRejectNotice] = useState('') // task-08：驳回提示（确认后亮出驳回了什么）
  const [activeTask, setActiveTask] = useState<string | null>(null) // task-11：⑤ 选中的任务（交作业/评分都对着它）
  const [subContent, setSubContent] = useState('') // task-11：要交的作业内容
  const [subs, setSubs] = useState<SubmissionItem[]>([]) // task-11：选中任务的提交列表（最新在顶）
  const [grading, setGrading] = useState(false) // task-11：评分进行中（真调 GLM 要等几秒~几十秒，按钮转圈防连点）
  const [progressPoints, setProgressPoints] = useState<ProgressPoint[]>([]) // task-12：进步轨迹点
  const [log, setLog] = useState<LogLine[]>([])

  // 统一走这里发请求：留痕 + 返回结果
  async function go(method: string, path: string, body?: Json): Promise<{ status: number; data: Json | string }> {
    const r = await api(method, path, body)
    setLog((old) => [{ req: `${method} ${path}`, status: r.status, resp: detailOf(r.data) }, ...old].slice(0, 20))
    return r
  }

  async function askHealth() {
    const r = await go('GET', '/health')
    setHealth(r.status === 200 ? '活着 ✓' : `不对劲：${r.status}`)
  }

  async function submitJd() {
    if (!jdText.trim()) return
    const r = await go('POST', '/jd', { text: jdText })
    if (r.status === 200) setJdId((r.data as Json).id as number)
  }

  async function doExtract() {
    if (jdId === null) return
    setRejectNotice('') // 新拆解开始，旧提示清场（pi 复验建议：防上一轮的驳回提示错位露脸）
    const r = await go('POST', `/jd/${jdId}/extract`)
    if (r.status === 200) {
      const items = (r.data as Json).items as RequirementItem[]
      setDraft(items)
      setRejected([])
    }
  }

  async function doConfirm() {
    if (jdId === null) return
    const r = await go('POST', `/jd/${jdId}/confirm`, { rejected_ids: rejected })
    if (r.status === 200) {
      const d = r.data as Json
      const ri = (d.rejected_items ?? []) as Array<{ id: string; description: string }>
      // task-08：驳回提示——手滑当场可见（只提示不禁止，D-014）
      setRejectNotice(
        ri.length > 0
          ? `已驳回了 ${ri.length} 条：` + ri.map((it) => `${it.id}（${it.description.slice(0, 20)}…）`).join('、')
          : `驳回 0 条，全部 ${d.kept} 条转正`,
      )
      setDraft([])
      await loadRequirements()
    }
  }

  async function loadRequirements() {
    if (jdId === null) return
    const r = await go('GET', `/jd/${jdId}/requirements`)
    if (r.status === 200) setConfirmed((r.data as Json).items as RequirementItem[])
  }

  // AI 起草任务卡（task-07）：纯建议接口——返回直接填进表单，建不建仍由人点「建任务」
  async function draftTask() {
    if (jdId === null || !taskReqId.trim()) return
    setDrafting(true)
    try {
      const r = await go('POST', `/jd/${jdId}/task-draft`, { requirement_id: taskReqId })
      if (r.status === 200) {
        setTaskTitle(String((r.data as Json).title ?? ''))
        setTaskDesc(String((r.data as Json).description ?? ''))
      }
    } finally {
      setDrafting(false)
    }
  }

  async function createTask() {
    if (jdId === null || !taskReqId.trim() || !taskTitle.trim()) return
    const r = await go('POST', `/jd/${jdId}/tasks`, {
      requirement_id: taskReqId,
      title: taskTitle,
      description: taskDesc,
    })
    if (r.status === 200) {
      setTaskTitle('')
      setTaskDesc('')
      await loadTasks()
    }
  }

  async function loadTasks() {
    if (jdId === null) return
    const r = await go('GET', `/jd/${jdId}/tasks`)
    if (r.status === 200) setTasks((r.data as Json).tasks as TaskItem[])
  }

  async function delTask(id: string) {
    if (jdId === null) return
    await go('DELETE', `/jd/${jdId}/tasks/${id}`)
    await loadTasks()
  }

  // ---------- task-11：交作业 + AI 评分 ----------

  // 选任务：⑤ 的所有操作都对着选中的任务
  async function pickTask(id: string) {
    setActiveTask(id)
    await loadSubs(id)
  }

  // 读回该任务的全部提交；后端给「最早在前」（原料顺序），页面反过来「最新在顶」——进步曲线从上往下读
  async function loadSubs(taskId: string) {
    if (jdId === null) return
    const r = await go('GET', `/jd/${jdId}/tasks/${taskId}/submissions`)
    if (r.status === 200) {
      const list = (r.data as Json).submissions as SubmissionItem[]
      setSubs([...list].reverse())
    }
  }

  async function submitWork() {
    if (jdId === null || activeTask === null || !subContent.trim()) return
    const r = await go('POST', `/jd/${jdId}/tasks/${activeTask}/submissions`, { content: subContent })
    if (r.status === 200) {
      setSubContent('')
      await loadSubs(activeTask)
    }
  }

  // AI 评分：真调 GLM 要等几秒~几十秒；只追加（G1/G2…）不改旧评分，总分服务器求和（D-020）
  // task-12：进步轨迹——每份提交的最新定稿分按时间排 + 相邻涨跌（最早在前=曲线阅读方向）
  async function loadProgress(taskId: string) {
    if (jdId === null) return
    const r = await go('GET', `/jd/${jdId}/tasks/${taskId}/progress`)
    if (r.status === 200) setProgressPoints((r.data as Json).points as ProgressPoint[])
  }

  async function gradeSub(subId: string) {
    if (jdId === null || activeTask === null) return
    setGrading(true)
    try {
      await go('POST', `/jd/${jdId}/tasks/${activeTask}/submissions/${subId}/grade`)
      await loadSubs(activeTask)
    } finally {
      setGrading(false)
    }
  }

  return (
    <div style={{ maxWidth: 760, margin: '0 auto', padding: 16 }}>
      <h2>ProofPath · 最薄版</h2>

      {/* ① 心跳 */}
      <p>
        后端状态：{health}{' '}
        <button onClick={askHealth}>问一声</button>
      </p>

      {/* ② 贴 JD 发号 */}
      <h3>① 贴 JD</h3>
      <textarea
        rows={4}
        style={{ width: '100%' }}
        placeholder="把招聘启事原文粘进来"
        value={jdText}
        onChange={(e) => setJdText(e.target.value)}
      />
      <button onClick={submitJd}>入库发号</button>
      {jdId !== null && <p>JD 编号：<b>{jdId}</b></p>}

      {/* ③ AI 拆解 */}
      <h3>② AI 拆解（要等 10~30 秒）</h3>
      <button onClick={doExtract} disabled={jdId === null}>
        拆解这个 JD
      </button>
      {draft.length > 0 && (
        <>
          <p>共 {draft.length} 条草稿。勾选要驳回的（不勾=默认转正）：</p>
          <ul style={{ listStyle: 'none', paddingLeft: 0 }}>
            {draft.map((it) => (
              <li key={it.id} style={{ marginBottom: 8 }}>
                <label>
                  <input
                    type="checkbox"
                    checked={rejected.includes(it.id)}
                    onChange={(e) =>
                      setRejected((old) => (e.target.checked ? [...old, it.id] : old.filter((x) => x !== it.id)))
                    }
                  />{' '}
                  <b>{it.id}</b> {it.description}
                  <span style={{ color: it.evidence_found ? 'green' : 'red' }}>
                    {' '}
                    {it.evidence_found ? '✓原文找到' : '✗对不上!'}
                  </span>
                </label>
              </li>
            ))}
          </ul>
          <button onClick={doConfirm}>确认：驳回勾选的，其余转正</button>
        </>
      )}

      {/* task-08：驳回提示——放在草稿区块外（pi 复验抓的虫：嵌在草稿区里会被
          「确认成功即清空草稿」连带卸载，提示刚设置就看不见） */}
      {rejectNotice && <p style={{ color: '#a50', fontWeight: 'bold' }}>⚠ {rejectNotice}</p>}

      {/* ④ 正式清单 */}
      <h3>③ 正式要求清单</h3>
      <button onClick={loadRequirements} disabled={jdId === null}>
        读回清单
      </button>
      {confirmed.length > 0 ? (
        <ol>
          {confirmed.map((it) => (
            <li key={it.id}>
              <b>{it.id}</b> {it.description}
            </li>
          ))}
        </ol>
      ) : (
        <p style={{ color: '#888' }}>（确认过才会显示）</p>
      )}

      {/* ⑤ 任务 */}
      <h3>④ 任务（挂在要求下）</h3>
      <p>
        要求编号 <input style={{ width: 60 }} value={taskReqId} onChange={(e) => setTaskReqId(e.target.value)} />{' '}
        <button onClick={draftTask} disabled={jdId === null || drafting || !taskReqId.trim()}>
          {drafting ? 'AI 起草中…' : 'AI 起草'}
        </button>
      </p>
      <p>
        任务标题 <input style={{ width: 300 }} value={taskTitle} onChange={(e) => setTaskTitle(e.target.value)} />
      </p>
      <p>
        <textarea
          rows={4}
          style={{ width: '100%' }}
          placeholder="任务描述（点 AI 起草自动填，也可以自己写）"
          value={taskDesc}
          onChange={(e) => setTaskDesc(e.target.value)}
        />
      </p>
      <button onClick={createTask} disabled={jdId === null}>
        建任务
      </button>{' '}
      <button onClick={loadTasks} disabled={jdId === null}>
        刷新列表
      </button>
      {tasks.length > 0 && (
        <ul>
          {tasks.map((t) => (
            <li key={t.id}>
              <b>{t.id}</b>（挂 {t.requirement_id}）{t.title}{' '}
              <button onClick={() => delTask(t.id)}>删</button>
            </li>
          ))}
        </ul>
      )}

      {/* ⑤ 交作业 + AI 评分（task-11）——流水线最后两环节 */}
      <h3>⑤ 交作业 + AI 评分</h3>
      {tasks.length === 0 && <p style={{ color: '#888' }}>（先在上面④建一个任务，这里才能交作业）</p>}
      {tasks.length > 0 && (
        <p>
          选任务：
          {tasks.map((t) => (
            <button
              key={t.id}
              onClick={() => pickTask(t.id)}
              style={activeTask === t.id ? { background: '#def0de', fontWeight: 'bold' } : undefined}
            >
              {activeTask === t.id ? `✓ ${t.id}` : t.id}
            </button>
          ))}
        </p>
      )}
      {activeTask !== null && (
        <>
          <p>
            往 <b>{activeTask}</b> 交作业（历史全留不设删除，错交就重交一次——多次提交就是进步曲线的原料）：
          </p>
          <textarea
            rows={4}
            style={{ width: '100%' }}
            placeholder="把作业内容粘进来（纯文本，D-007）"
            value={subContent}
            onChange={(e) => setSubContent(e.target.value)}
          />
          <button onClick={submitWork} disabled={!subContent.trim()}>
            交这份作业
          </button>{' '}
          <button onClick={() => activeTask !== null && loadSubs(activeTask)}>刷新提交列表</button>
          <p style={{ color: '#888', fontSize: 13 }}>
            评分是建议不是判决（D-020）：完没完成由你定。同一份作业可反复评（G1/G2…追加不覆盖）；总分由服务器按各条求和，不信模型口算。
          </p>
          {subs.map((s) => (
            <div key={s.id} style={{ border: '1px solid #ccc', borderRadius: 6, padding: 8, marginBottom: 8 }}>
              <p>
                <b>{s.id}</b>（{s.created_at}）{' '}
                {s.content.length > 50 ? `${s.content.slice(0, 50)}…` : s.content}
              </p>
              <button onClick={() => gradeSub(s.id)} disabled={grading}>
                {grading
                  ? 'AI 评分中（要等几秒~几十秒）…'
                  : (s.grades?.length ?? 0) > 0
                    ? '再评一次'
                    : 'AI 评分'}
              </button>{' '}
              <button onClick={() => loadProgress(activeTask!)} disabled={grading}>
                进步轨迹
              </button>
              {(s.grades ?? []).map((g) => (
                <div key={g.id} style={{ marginTop: 8, background: '#fafafa', padding: 8, borderRadius: 4 }}>
                  <p>
                    <b>{g.id}</b>（{g.graded_at}）得分 <b>{g.total_score}/{g.max_total}</b> —— {g.summary}
                  </p>
                  <ul style={{ margin: 0, paddingLeft: 20 }}>
                    {g.rubric.map((c) => (
                      <li key={c.id}>
                        <b>{c.id}</b> {c.criterion}：{c.score}/{c.max_score} —— {c.comment}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          ))}
        </>
      )}

      {/* task-12：进步轨迹（点「进步轨迹」按钮显示；≥2 点才有涨跌标记） */}
      {progressPoints.length > 0 && (
        <div style={{ marginTop: 12, border: '1px dashed #9a7', borderRadius: 6, padding: 10, background: '#f6faf6' }}>
          <b>📈 进步轨迹（{activeTask}）</b>——每份作业取最新一次评分当定稿分，相邻两版比涨跌：
          <p style={{ fontFamily: 'monospace' }}>
            {progressPoints.map((p, i) => (
              <span key={p.sub_id}>
                {i > 0 && ' → '}
                {p.sub_id} <b>{p.total_score}/{p.max_total}</b>
                {p.diff_label && (
                  <span style={{ color: p.diff && p.diff > 0 ? 'green' : p.diff && p.diff < 0 ? '#c33' : '#888' }}>
                    {' '}({p.diff_label})
                  </span>
                )}
              </span>
            ))}
          </p>
          <p style={{ color: '#888', fontSize: 13 }}>
            曲线语义：每一版比上一版好多少——这就是你的「可证明的进步」，W6 证据卡的原料。
          </p>
        </div>
      )}

      {/* ⑥ 操作留痕（最近 20 条） */}
      <h3>操作留痕（最近 20 条）</h3>
      <ul style={{ fontFamily: 'monospace', fontSize: 13 }}>
        {log.map((l, i) => (
          <li key={i}>
            {l.req} → <b>{l.status}</b> {l.resp}
          </li>
        ))}
      </ul>
    </div>
  )
}

export default App
