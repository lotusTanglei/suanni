import { useEffect, useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { KeyRound, Plus, Save, Trash2, ArrowLeft } from 'lucide-react'
import { useStore } from '../store/useStore'
import type { LLMProfile } from '../types'

type FormState = {
  id?: number
  name: string
  provider: string
  model: string
  base_url: string
  api_key: string
}

const emptyForm: FormState = { name: '', provider: 'openai_compatible', model: '', base_url: '', api_key: '' }

export default function LLMManager() {
  const { llmProfiles, setLlmProfiles, setView, setError } = useStore()
  const [loading, setLoading] = useState(false)
  const [form, setForm] = useState<FormState>(emptyForm)
  const [editingId, setEditingId] = useState<number | null>(null)

  const canSubmit = useMemo(() => {
    return Boolean(form.name.trim() && form.provider.trim() && form.model.trim() && (editingId ? true : form.api_key.trim()))
  }, [form, editingId])

  const load = async () => {
    setLoading(true)
    try {
      const res = await fetch('/api/llms')
      const data = (await res.json()) as LLMProfile[]
      setLlmProfiles(Array.isArray(data) ? data : [])
    } catch {
      setError('加载 LLM 列表失败')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const startCreate = () => {
    setEditingId(null)
    setForm(emptyForm)
  }

  const startEdit = (p: LLMProfile) => {
    setEditingId(p.id)
    setForm({
      id: p.id,
      name: p.name,
      provider: p.provider,
      model: p.model,
      base_url: p.base_url || '',
      api_key: '',
    })
  }

  const submit = async () => {
    if (!canSubmit) return
    setLoading(true)
    try {
      if (editingId) {
        const body: any = {
          name: form.name,
          provider: form.provider,
          model: form.model,
          base_url: form.base_url || null,
        }
        if (form.api_key.trim()) body.api_key = form.api_key
        const res = await fetch(`/api/llms/${editingId}`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        })
        if (!res.ok) {
          let msg = await res.text()
          try {
            const j = JSON.parse(msg)
            msg = j.detail || msg
          } catch {
          }
          throw new Error(msg)
        }
      } else {
        const res = await fetch('/api/llms', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name: form.name,
            provider: form.provider,
            model: form.model,
            base_url: form.base_url || null,
            api_key: form.api_key,
          }),
        })
        if (!res.ok) {
          let msg = await res.text()
          try {
            const j = JSON.parse(msg)
            msg = j.detail || msg
          } catch {
          }
          throw new Error(msg)
        }
      }
      await load()
      startCreate()
    } catch (e) {
      const msg = e instanceof Error ? e.message : '保存失败'
      setError(msg || '保存失败')
    } finally {
      setLoading(false)
    }
  }

  const remove = async (id: number) => {
    setLoading(true)
    try {
      const res = await fetch(`/api/llms/${id}`, { method: 'DELETE' })
      if (!res.ok) throw new Error(await res.text())
      await load()
      if (editingId === id) startCreate()
    } catch {
      setError('删除失败')
    } finally {
      setLoading(false)
    }
  }

  return (
    <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} className="w-full max-w-5xl">
      <div className="glass-card rounded-2xl p-6 border border-white/10 space-y-6">
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <div className="text-xs text-neon-purple font-mono uppercase tracking-widest">LLM Registry</div>
            <div className="text-white font-display text-2xl">LLM 管理</div>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setView('lobby')}
              className="px-3 py-2 rounded-xl border border-white/10 bg-white/5 hover:bg-white/10 text-white/80 flex items-center gap-2"
            >
              <ArrowLeft className="w-4 h-4" />
              <span className="text-sm">返回</span>
            </button>
            <button
              type="button"
              onClick={startCreate}
              className="px-3 py-2 rounded-xl border border-white/10 bg-white/5 hover:bg-white/10 text-white/80 flex items-center gap-2"
            >
              <Plus className="w-4 h-4" />
              <span className="text-sm">新建</span>
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-2">
            <div className="text-xs text-white/60">Name</div>
            <input
              value={form.name}
              onChange={(e) => setForm((s) => ({ ...s, name: e.target.value }))}
              placeholder="例如: Zhipu-Prod / OpenAI-Dev"
              className="w-full bg-surface/50 border border-white/10 rounded-xl p-4 text-white placeholder:text-white/20 focus:outline-none focus:ring-1 focus:ring-neon-purple focus:border-neon-purple transition-all"
            />
          </div>
          <div className="space-y-2">
            <div className="text-xs text-white/60">Provider</div>
            <input
              value={form.provider}
              onChange={(e) => setForm((s) => ({ ...s, provider: e.target.value }))}
              placeholder="openai_compatible"
              className="w-full bg-surface/50 border border-white/10 rounded-xl p-4 text-white placeholder:text-white/20 focus:outline-none focus:ring-1 focus:ring-neon-purple focus:border-neon-purple transition-all"
            />
          </div>
          <div className="space-y-2">
            <div className="text-xs text-white/60">Model</div>
            <input
              value={form.model}
              onChange={(e) => setForm((s) => ({ ...s, model: e.target.value }))}
              placeholder="例如: glm-4-flash / gpt-4o-mini"
              className="w-full bg-surface/50 border border-white/10 rounded-xl p-4 text-white placeholder:text-white/20 focus:outline-none focus:ring-1 focus:ring-neon-purple focus:border-neon-purple transition-all"
            />
          </div>
          <div className="space-y-2">
            <div className="text-xs text-white/60">Base URL (可选)</div>
            <input
              value={form.base_url}
              onChange={(e) => setForm((s) => ({ ...s, base_url: e.target.value }))}
              placeholder="例如: https://api.openai.com/v1"
              className="w-full bg-surface/50 border border-white/10 rounded-xl p-4 text-white placeholder:text-white/20 focus:outline-none focus:ring-1 focus:ring-neon-purple focus:border-neon-purple transition-all"
            />
          </div>
          <div className="space-y-2 md:col-span-2">
            <div className="flex items-center gap-2 text-xs text-white/60">
              <KeyRound className="w-3.5 h-3.5" />
              <span>API Key {editingId ? '(不填则不修改)' : '(必填)'}</span>
            </div>
            <input
              type="password"
              value={form.api_key}
              onChange={(e) => setForm((s) => ({ ...s, api_key: e.target.value }))}
              placeholder="sk-... 或供应商 key"
              className="w-full bg-surface/50 border border-white/10 rounded-xl p-4 text-white placeholder:text-white/20 focus:outline-none focus:ring-1 focus:ring-neon-purple focus:border-neon-purple transition-all"
            />
          </div>
        </div>

        <div className="flex items-center justify-end">
          <button
            type="button"
            onClick={submit}
            disabled={!canSubmit || loading}
            className="px-4 py-3 rounded-xl font-semibold flex items-center gap-2 bg-white text-black hover:bg-white/90 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Save className="w-4 h-4" />
            <span>{editingId ? '保存修改' : '创建 LLM'}</span>
          </button>
        </div>

        <div className="border-t border-white/10 pt-4">
          <div className="text-sm text-white/70 mb-3">已注册 LLM</div>
          <div className="space-y-2">
            {llmProfiles.map((p) => (
              <div
                key={p.id}
                className="flex items-center justify-between rounded-xl border border-white/10 bg-white/5 px-4 py-3"
              >
                <div className="min-w-0">
                  <div className="text-white font-medium truncate">
                    {p.name} <span className="text-white/50 text-xs">#{p.id}</span>
                  </div>
                  <div className="text-xs text-white/50 truncate">
                    {p.provider}:{p.model} {p.base_url ? `· ${p.base_url}` : ''}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <div className={`text-xs px-2 py-1 rounded-full border ${p.has_key ? 'border-neon-green/30 text-neon-green bg-neon-green/10' : 'border-white/10 text-white/50 bg-white/5'}`}>
                    {p.has_key ? 'has_key' : 'no_key'}
                  </div>
                  <button
                    type="button"
                    onClick={() => startEdit(p)}
                    className="px-3 py-2 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-white/80 text-sm"
                  >
                    编辑
                  </button>
                  <button
                    type="button"
                    onClick={() => remove(p.id)}
                    className="p-2 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-white/70"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
            {!llmProfiles.length && <div className="text-sm text-white/40">暂无 LLM，请先创建</div>}
          </div>
        </div>
      </div>
    </motion.div>
  )
}
