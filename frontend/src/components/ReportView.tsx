import { motion } from 'framer-motion'
import ReactMarkdown from 'react-markdown'
import { Download, RefreshCw, FileText } from 'lucide-react'
import { useStore } from '../store/useStore'

export default function ReportView() {
  const store = useStore()

  // Mocking the final document if not set
  const documentContent = store.finalDocument || `
# AI 圆桌会议总结报告

## 1. 会议议题与背景
**议题**：${store.topic || '未知议题'}
**参与模式**：${store.humanMode === 'participant' ? '人类参会' : '仅旁观'}
**讨论轮次**：${store.currentTurn} / ${store.maxTurns}

## 2. 参会者及核心立场简介
- **${store.hostName} (主持人)**: ${store.hostPersona}
${store.participants.map(p => `- **${p.name}**: ${p.role_description}`).join('\n')}

## 3. 核心讨论观点摘要
- 技术视角认为这极大地提升了生产力，是不可逆的趋势。
- 伦理视角认为人类需要保留对系统的控制权，避免过度依赖。

## 4. 结论或共识
通过多方辩论，大家达成初步共识：AI 不会完全取代人类，而是作为强大的增强工具，需要建立完善的监管机制。
  `

  const handleDownload = () => {
    const blob = new Blob([documentContent], { type: 'text/markdown' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `Roundtable_Report_${new Date().getTime()}.md`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  return (
    <motion.div 
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className="glass-card w-full max-w-4xl h-[90vh] rounded-2xl flex flex-col overflow-hidden relative"
    >
      {/* Header */}
      <div className="p-6 border-b border-white/10 flex items-center justify-between bg-surface/50 backdrop-blur-xl z-20">
        <div className="flex items-center space-x-3 text-neon-blue">
          <FileText className="w-6 h-6" />
          <h2 className="font-display text-xl font-bold uppercase tracking-widest text-white">会议纪要 (Report)</h2>
        </div>
        <div className="flex items-center space-x-4">
          <button 
            onClick={handleDownload}
            className="flex items-center space-x-2 px-4 py-2 rounded-lg bg-neon-blue/10 text-neon-blue hover:bg-neon-blue hover:text-black transition-all border border-neon-blue/30"
          >
            <Download className="w-4 h-4" />
            <span className="text-sm font-bold uppercase tracking-wider">下载 Markdown</span>
          </button>
          <button 
            onClick={() => store.reset()}
            className="flex items-center space-x-2 px-4 py-2 rounded-lg bg-white/5 text-white/70 hover:bg-white/10 hover:text-white transition-all border border-white/10"
          >
            <RefreshCw className="w-4 h-4" />
            <span className="text-sm font-bold uppercase tracking-wider">重新开始</span>
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-8 md:p-12 scroll-smooth">
        <div className="prose prose-invert prose-neon max-w-none">
          <ReactMarkdown
            components={{
              h1: ({node, ...props}) => <h1 className="text-3xl font-display font-bold text-white mb-8 pb-4 border-b border-white/10" {...props} />,
              h2: ({node, ...props}) => <h2 className="text-xl font-display font-semibold text-neon-blue mt-12 mb-6 flex items-center before:content-[''] before:w-1 before:h-6 before:bg-neon-blue before:mr-3" {...props} />,
              h3: ({node, ...props}) => <h3 className="text-lg font-bold text-white/90 mt-8 mb-4" {...props} />,
              p: ({node, ...props}) => <p className="text-white/70 leading-relaxed mb-6 text-justify" {...props} />,
              ul: ({node, ...props}) => <ul className="space-y-3 mb-6 text-white/70 list-none pl-0" {...props} />,
              li: ({node, ...props}) => <li className="flex items-start before:content-['•'] before:text-neon-purple before:mr-3 before:font-bold" {...props} />,
              strong: ({node, ...props}) => <strong className="text-white font-semibold" {...props} />,
            }}
          >
            {documentContent}
          </ReactMarkdown>
        </div>
      </div>
    </motion.div>
  )
}