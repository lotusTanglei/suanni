import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { Settings2, Play, Users, Eye, KeyRound, Settings } from 'lucide-react'
import { useStore } from '../store/useStore'

export default function Lobby() {
  const {
    topic,
    setTopic,
    humanMode,
    setHumanMode,
    maxTurns,
    setMaxTurns,
    startSession,
    setView,
    llmProfiles,
    setLlmProfiles,
    selectedLlmProfileIds,
    toggleSelectedLlm,
    setError,
  } = useStore()
  const [loading, setLoading] = useState(false)
  const [slotsById, setSlotsById] = useState<Record<number, number>>({})
  const [hostId, setHostId] = useState<number | null>(null)

  useEffect(() => {
    const load = async () => {
      try {
        const res = await fetch('/api/llms')
        const data = await res.json()
        if (Array.isArray(data)) setLlmProfiles(data)
      } catch {
        setError('加载 LLM 列表失败')
      }
    }
    load()
  }, [])

  useEffect(() => {
    setSlotsById((prev) => {
      const next: Record<number, number> = {}
      for (const id of selectedLlmProfileIds) {
        next[id] = prev[id] ?? 1
      }
      return next
    })
    setHostId((prev) => {
      if (prev && selectedLlmProfileIds.includes(prev)) return prev
      return selectedLlmProfileIds.length ? selectedLlmProfileIds[0] : null
    })
  }, [selectedLlmProfileIds])

  const handleStart = async () => {
    if (!topic.trim()) return
    setLoading(true)
    
    try {
      const response = await fetch('/api/meetings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          topic,
          human_mode: humanMode,
          max_turns: maxTurns,
          invites: selectedLlmProfileIds.map((id) => ({ llm_profile_id: id, slots: slotsById[id] ?? 1 })),
          host_llm_profile_id: hostId ?? undefined,
        })
      })
      const data = await response.json()
      if (data.meeting_id) {
        startSession(String(data.meeting_id))
      }
    } catch (error) {
      console.error(error)
      setError('创建会议失败')
    }
    
    setLoading(false)
  }

  return (
    <motion.div 
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass-card w-full max-w-2xl p-8 md:p-12 rounded-2xl relative overflow-hidden"
    >
      <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-neon-purple via-neon-blue to-neon-green" />
      
      <div className="mb-10 text-center space-y-4">
        <h1 className="font-display text-4xl md:text-5xl font-bold tracking-tight text-white">
          AI <span className="text-gradient">Roundtable</span>
        </h1>
        <p className="text-white/60 text-lg">发起一场由多智能体参与的深度沉浸式圆桌会议</p>
      </div>

      <div className="space-y-8">
        <div className="space-y-3">
          <label className="flex items-center space-x-2 text-sm font-medium text-white/80 uppercase tracking-wider">
            <Settings2 className="w-4 h-4 text-neon-blue" />
            <span>核心议题 (Topic)</span>
          </label>
          <div className="relative group">
            <textarea
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="例如: AI是否会取代人类程序员？"
              className="w-full bg-surface/50 border border-white/10 rounded-xl p-4 text-white placeholder:text-white/20 focus:outline-none focus:ring-1 focus:ring-neon-blue focus:border-neon-blue transition-all resize-none min-h-[100px]"
            />
            <div className="absolute bottom-0 left-0 h-[1px] w-0 bg-neon-blue transition-all duration-500 group-focus-within:w-full" />
          </div>
        </div>

        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <label className="flex items-center space-x-2 text-sm font-medium text-white/80 uppercase tracking-wider">
              <KeyRound className="w-4 h-4 text-neon-purple" />
              <span>选择 LLM 池 (至少 2 个)</span>
            </label>
            <button
              type="button"
              onClick={() => setView('llms')}
              className="px-3 py-2 rounded-xl border border-white/10 bg-white/5 hover:bg-white/10 text-white/80 flex items-center gap-2"
            >
              <Settings className="w-4 h-4" />
              <span className="text-sm">管理 LLM</span>
            </button>
          </div>

          <div className="space-y-2">
            {llmProfiles.map((p) => {
              const checked = selectedLlmProfileIds.includes(p.id)
              const slots = slotsById[p.id] ?? 1
              return (
                <div
                  key={p.id}
                  className={`w-full text-left rounded-xl border px-4 py-3 transition-colors ${
                    checked ? 'border-neon-purple/40 bg-neon-purple/10' : 'border-white/10 bg-white/5 hover:bg-white/10'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div className="min-w-0">
                      <div className="text-white font-medium truncate">{p.name}</div>
                      <div className="text-xs text-white/50 truncate">
                        {p.provider}:{p.model} {p.base_url ? `· ${p.base_url}` : ''}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => toggleSelectedLlm(p.id)}
                      className={`text-xs px-2 py-1 rounded-full border ${checked ? 'border-neon-purple/30 text-neon-purple bg-neon-purple/10' : 'border-white/10 text-white/50 bg-white/5'}`}
                    >
                      {checked ? '已选择' : '未选择'}
                    </button>
                  </div>
                  {checked && (
                    <div className="mt-3 flex items-center justify-between gap-3">
                      <button
                        type="button"
                        onClick={() => setHostId(p.id)}
                        className={`text-xs px-3 py-1.5 rounded-full border ${
                          hostId === p.id ? 'border-neon-green/40 bg-neon-green/10 text-neon-green' : 'border-white/10 bg-white/5 text-white/60 hover:text-white/80'
                        }`}
                      >
                        {hostId === p.id ? '主持人' : '设为主持人'}
                      </button>
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-white/50">角色数</span>
                        <button
                          type="button"
                          onClick={() => setSlotsById((s) => ({ ...s, [p.id]: Math.max(1, (s[p.id] ?? 1) - 1) }))}
                          className="w-8 h-8 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-white/80"
                        >
                          -
                        </button>
                        <div className="w-10 text-center text-white/80">{slots}</div>
                        <button
                          type="button"
                          onClick={() => setSlotsById((s) => ({ ...s, [p.id]: Math.min(5, (s[p.id] ?? 1) + 1) }))}
                          className="w-8 h-8 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-white/80"
                        >
                          +
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              )
            })}
            {!llmProfiles.length && (
              <div className="text-sm text-white/40">
                还没有可用的 LLM。请先点“管理 LLM”创建。
              </div>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="space-y-3">
            <label className="text-sm font-medium text-white/80 uppercase tracking-wider">
              参与模式 (Mode)
            </label>
            <div className="flex bg-surface/50 border border-white/10 rounded-xl p-1 relative">
              <button
                onClick={() => setHumanMode('observer')}
                className={`flex-1 flex items-center justify-center space-x-2 py-3 rounded-lg text-sm transition-all ${
                  humanMode === 'observer' ? 'bg-white/10 text-white shadow-sm' : 'text-white/50 hover:text-white/80'
                }`}
              >
                <Eye className="w-4 h-4" />
                <span>旁观者</span>
              </button>
              <button
                onClick={() => setHumanMode('participant')}
                className={`flex-1 flex items-center justify-center space-x-2 py-3 rounded-lg text-sm transition-all ${
                  humanMode === 'participant' ? 'bg-white/10 text-white shadow-sm' : 'text-white/50 hover:text-white/80'
                }`}
              >
                <Users className="w-4 h-4" />
                <span>参会者</span>
              </button>
            </div>
          </div>

          <div className="space-y-3">
            <label className="text-sm font-medium text-white/80 uppercase tracking-wider">
              最大轮次 (Max Turns)
            </label>
            <div className="relative group">
              <input
                type="number"
                min="3"
                max="50"
                value={maxTurns}
                onChange={(e) => setMaxTurns(parseInt(e.target.value))}
                className="w-full bg-surface/50 border border-white/10 rounded-xl p-4 text-white focus:outline-none focus:ring-1 focus:ring-neon-green focus:border-neon-green transition-all"
              />
              <div className="absolute bottom-0 left-0 h-[1px] w-0 bg-neon-green transition-all duration-500 group-focus-within:w-full" />
            </div>
          </div>
        </div>

        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={handleStart}
          disabled={!topic.trim() || loading || selectedLlmProfileIds.length < 2}
          className="w-full py-4 mt-4 rounded-xl font-bold tracking-wide flex items-center justify-center space-x-3 transition-all
            bg-white text-black hover:bg-white/90 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? (
            <div className="w-5 h-5 border-2 border-black border-t-transparent rounded-full animate-spin" />
          ) : (
            <>
              <span>启动圆桌会议</span>
              <Play className="w-5 h-5 fill-current" />
            </>
          )}
        </motion.button>
      </div>
    </motion.div>
  )
}
