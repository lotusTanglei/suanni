import { useState } from 'react'
import { motion } from 'framer-motion'
import { Settings2, Play, Users, Eye } from 'lucide-react'
import { useStore } from '../store/useStore'

export default function Lobby() {
  const { topic, setTopic, humanMode, setHumanMode, maxTurns, setMaxTurns, startSession } = useStore()
  const [loading, setLoading] = useState(false)

  const handleStart = async () => {
    if (!topic.trim()) return
    setLoading(true)
    
    try {
      const response = await fetch('/api/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ topic, human_mode: humanMode, max_turns: maxTurns })
      })
      const data = await response.json()
      if (data.session_id) {
        startSession(data.session_id)
      }
    } catch (error) {
      console.error(error)
      // For demo or if API is not ready, mock a session ID
      startSession('mock-session-' + Date.now())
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
          disabled={!topic.trim() || loading}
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