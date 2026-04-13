import { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Mic, User, Server, Send } from 'lucide-react'
import { useStore } from '../store/useStore'

export default function LiveRoom() {
  const store = useStore()
  const scrollRef = useRef<HTMLDivElement>(null)
  const [humanInput, setHumanInput] = useState('')

  // Auto-scroll
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTo({
        top: scrollRef.current.scrollHeight,
        behavior: 'smooth'
      })
    }
  }, [store.messages, store.status])

  // Mock SSE connection for demo
  useEffect(() => {
    if (store.status === 'recruiting') {
      // Mocking the API flow
      setTimeout(() => {
        store.setHostInfo('王总', '犀利直接、注重商业落地')
        store.setParticipants([
          { name: '极客小李', role_description: '坚信技术改变世界，代码至上' },
          { name: '哲学教授', role_description: '从伦理和人类本质思考问题' }
        ])
        store.setStatus('discussing')
        
        setTimeout(() => {
          store.addMessage({
            id: '1', speaker: '王总', role: 'host',
            content: `大家好，我是王总。今天的议题是：“${store.topic}”。这个问题很现实，我们直接点，先听听技术视角的看法。极客小李，你先说。`,
            timestamp: new Date().toISOString()
          })
          
          if (store.humanMode === 'participant') {
            setTimeout(() => {
              store.setStatus('waiting_human')
            }, 3000)
          } else {
            setTimeout(() => {
              store.setStatus('summarizing')
              setTimeout(() => {
                store.setStatus('finished')
              }, 2000)
            }, 3000)
          }
        }, 2000)
      }, 2000)
    }
  }, [store.status])

  const handleHumanSubmit = () => {
    if (!humanInput.trim()) return
    store.addMessage({
      id: Date.now().toString(), speaker: 'Human', role: 'human',
      content: humanInput, timestamp: new Date().toISOString()
    })
    setHumanInput('')
    store.setStatus('summarizing')
    setTimeout(() => {
      store.setStatus('finished')
    }, 2000)
  }

  return (
    <div className="w-full max-w-6xl h-[90vh] flex flex-col md:flex-row gap-6">
      {/* Sidebar - Participants */}
      <motion.div 
        initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }}
        className="glass-card w-full md:w-80 rounded-2xl p-6 flex flex-col space-y-6 flex-shrink-0"
      >
        <div className="flex items-center space-x-3 text-neon-purple pb-4 border-b border-white/10">
          <Server className="w-5 h-5" />
          <h2 className="font-display font-bold tracking-widest uppercase">参会者阵容</h2>
        </div>

        <div className="flex-1 overflow-y-auto space-y-4 pr-2">
          {store.status === 'recruiting' ? (
            <div className="flex flex-col items-center justify-center h-full space-y-4 text-white/50">
              <div className="w-8 h-8 border-2 border-neon-purple border-t-transparent rounded-full animate-spin" />
              <p className="text-sm tracking-wider animate-pulse">正在匹配最优智能体...</p>
            </div>
          ) : (
            <>
              {/* Host Card */}
              <div className="relative group">
                <div className="absolute inset-0 bg-gradient-to-r from-neon-purple/20 to-transparent rounded-xl opacity-0 group-hover:opacity-100 transition-opacity" />
                <div className="p-4 rounded-xl border border-neon-purple/30 bg-surface/80 flex items-start space-x-4">
                  <div className="w-10 h-10 rounded-full bg-neon-purple/20 flex items-center justify-center flex-shrink-0">
                    <Mic className="w-5 h-5 text-neon-purple" />
                  </div>
                  <div>
                    <div className="flex items-center space-x-2">
                      <span className="font-bold text-white">{store.hostName || 'Host'}</span>
                      <span className="text-[10px] uppercase px-2 py-0.5 rounded-full bg-neon-purple/20 text-neon-purple">主持人</span>
                    </div>
                    <p className="text-xs text-white/50 mt-1 line-clamp-2">{store.hostPersona}</p>
                  </div>
                </div>
              </div>

              {/* Participant Cards */}
              <AnimatePresence>
                {store.participants.map((p, i) => (
                  <motion.div
                    key={p.name}
                    initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.1 }}
                    className="p-4 rounded-xl border border-white/5 bg-surface/40 flex items-start space-x-4"
                  >
                    <div className="w-10 h-10 rounded-full bg-white/5 flex items-center justify-center flex-shrink-0">
                      <User className="w-5 h-5 text-white/40" />
                    </div>
                    <div>
                      <span className="font-bold text-white text-sm">{p.name}</span>
                      <p className="text-xs text-white/40 mt-1 line-clamp-2">{p.role_description}</p>
                    </div>
                  </motion.div>
                ))}
              </AnimatePresence>
            </>
          )}
        </div>
      </motion.div>

      {/* Main Chat Area */}
      <motion.div 
        initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}
        className="glass-card flex-1 rounded-2xl flex flex-col overflow-hidden relative"
      >
        {/* Header */}
        <div className="p-6 border-b border-white/5 bg-surface/50 backdrop-blur-md z-10">
          <div className="text-xs text-neon-green font-mono uppercase tracking-widest mb-2">
            Turn {store.currentTurn} / {store.maxTurns}
          </div>
          <h3 className="font-display text-xl text-white font-medium line-clamp-1">{store.topic}</h3>
        </div>

        {/* Messages */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto p-6 space-y-8 scroll-smooth pb-32">
          {store.messages.map((msg) => (
            <motion.div 
              initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
              key={msg.id} 
              className={`flex flex-col ${msg.role === 'human' ? 'items-end' : 'items-start'}`}
            >
              <span className="text-xs text-white/40 mb-2 uppercase tracking-wider pl-4">
                {msg.speaker} {msg.role === 'host' && '(主持人)'}
              </span>
              <div className={`
                max-w-[85%] p-5 rounded-2xl text-sm leading-relaxed shadow-lg
                ${msg.role === 'host' ? 'bg-neon-purple/10 border border-neon-purple/20 text-white rounded-tl-sm' : ''}
                ${msg.role === 'participant' ? 'bg-surface border border-white/10 text-white/90 rounded-tl-sm' : ''}
                ${msg.role === 'human' ? 'bg-neon-green/10 border border-neon-green/20 text-white rounded-tr-sm' : ''}
              `}>
                {msg.content}
              </div>
            </motion.div>
          ))}
          
          {store.status === 'summarizing' && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center space-x-3 text-neon-blue p-4">
              <div className="w-4 h-4 border-2 border-neon-blue border-t-transparent rounded-full animate-spin" />
              <span className="text-sm uppercase tracking-widest font-mono">生成会议总结中...</span>
            </motion.div>
          )}
        </div>

        {/* Input Area for Human */}
        <AnimatePresence>
          {store.status === 'waiting_human' && (
            <motion.div 
              initial={{ opacity: 0, y: 50 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 50 }}
              className="absolute bottom-0 left-0 w-full p-6 bg-gradient-to-t from-background via-background/90 to-transparent"
            >
              <div className="relative group">
                <input
                  type="text"
                  value={humanInput}
                  onChange={(e) => setHumanInput(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleHumanSubmit()}
                  placeholder="轮到您发言了..."
                  className="w-full bg-surface/80 border border-neon-green/30 rounded-xl py-4 pl-6 pr-16 text-white focus:outline-none focus:ring-1 focus:ring-neon-green backdrop-blur-xl shadow-[0_0_30px_rgba(0,255,157,0.1)]"
                  autoFocus
                />
                <button 
                  onClick={handleHumanSubmit}
                  className="absolute right-2 top-1/2 -translate-y-1/2 p-2 bg-neon-green text-black rounded-lg hover:bg-white transition-colors"
                >
                  <Send className="w-4 h-4" />
                </button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>
    </div>
  )
}