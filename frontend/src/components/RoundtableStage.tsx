import { useEffect, useMemo, useRef, useState } from 'react'
import { motion } from 'framer-motion'
import { X } from 'lucide-react'
import type { Participant } from '../types'

type AgentKind = 'host' | 'participant' | 'human'

export type RoundtableAgent = {
  id: string
  name: string
  kind: AgentKind
  llmName?: string
  roleLabel: string
  prompt?: string
  temperature?: number
}

function inferLlmDisplayName(modelName?: string, fallback?: string) {
  if (fallback) return fallback
  const m = (modelName || '').toLowerCase()
  if (!m) return undefined
  if (m.includes('gpt-4o')) return 'GPT-4o'
  if (m.includes('gpt-4')) return 'GPT-4'
  if (m.includes('claude')) return 'Claude'
  if (m.includes('glm-4')) return 'GLM-4'
  if (m.includes('wenxin') || m.includes('ernie')) return '文心一言'
  return modelName
}

function formatTemperature(t?: number) {
  if (t === undefined || t === null) return undefined
  return Number.isFinite(t) ? String(t) : undefined
}

function useSupportsHover() {
  const [supports, setSupports] = useState(false)
  useEffect(() => {
    if (typeof window === 'undefined') return
    const mq = window.matchMedia('(hover: hover)')
    const update = () => setSupports(Boolean(mq.matches))
    update()
    mq.addEventListener('change', update)
    return () => mq.removeEventListener('change', update)
  }, [])
  return supports
}

function AgentDetails({ agent }: { agent: RoundtableAgent }) {
  const llm = agent.llmName || '未提供'
  const role = agent.roleLabel || '未提供'
  const prompt = agent.prompt || '未提供（后端未上报）'
  const temp = formatTemperature(agent.temperature) || '未提供（后端未上报）'

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-1 gap-2">
        <div className="flex items-center justify-between text-sm">
          <span className="text-white/60">LLMS</span>
          <span className="text-white font-medium">{llm}</span>
        </div>
        <div className="flex items-center justify-between text-sm">
          <span className="text-white/60">身份角色</span>
          <span className="text-white font-medium">{role}</span>
        </div>
        <div className="flex items-center justify-between text-sm">
          <span className="text-white/60">发散程度</span>
          <span className="text-white font-medium">{temp}</span>
        </div>
      </div>
      <div className="space-y-2">
        <div className="text-white/60 text-sm">Prompt</div>
        <div className="max-h-56 overflow-auto rounded-xl border border-white/10 bg-surface/40 p-3 text-sm text-white/85 whitespace-pre-wrap leading-relaxed">
          {prompt}
        </div>
      </div>
    </div>
  )
}

export default function RoundtableStage(props: {
  host: {
    name: string
    persona?: string
    modelName?: string
    llmName?: string
    prompt?: string
    temperature?: number
  }
  participants: Participant[]
  humanMode: 'observer' | 'participant'
  activeSpeaker?: string
}) {
  const supportsHover = useSupportsHover()
  const hoverTimerRef = useRef<number | null>(null)
  const [tooltip, setTooltip] = useState<{ agent: RoundtableAgent; rect: DOMRect } | null>(null)
  const [modalAgent, setModalAgent] = useState<RoundtableAgent | null>(null)

  const agents = useMemo(() => {
    const host: RoundtableAgent = {
      id: 'host',
      name: props.host.name || 'Host',
      kind: 'host',
      llmName: inferLlmDisplayName(props.host.modelName, props.host.llmName),
      roleLabel: '主持人',
      prompt: props.host.prompt,
      temperature: props.host.temperature,
    }

    const ps: RoundtableAgent[] = props.participants.map((p, idx) => ({
      id: `p-${idx}-${p.name}`,
      name: p.name,
      kind: 'participant',
      llmName: inferLlmDisplayName(p.model_name, p.llm_name),
      roleLabel: p.agent_role || '参会者',
      prompt: p.prompt,
      temperature: p.temperature,
    }))

    const human: RoundtableAgent | null =
      props.humanMode === 'participant'
        ? {
            id: 'human',
            name: 'Human',
            kind: 'human',
            llmName: 'Human',
            roleLabel: '参会者',
            prompt: undefined,
            temperature: undefined,
          }
        : null

    return [host, ...ps, ...(human ? [human] : [])]
  }, [props.host, props.participants, props.humanMode])

  const circleAgents = useMemo(() => {
    const [host, ...rest] = agents
    return { host, rest }
  }, [agents])

  useEffect(() => {
    if (!modalAgent) return
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setModalAgent(null)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [modalAgent])

  useEffect(() => {
    return () => {
      if (hoverTimerRef.current) window.clearTimeout(hoverTimerRef.current)
    }
  }, [])

  const openTooltip = (agent: RoundtableAgent, el: HTMLElement) => {
    const rect = el.getBoundingClientRect()
    setTooltip({ agent, rect })
  }

  const closeTooltip = () => setTooltip(null)

  const onEnter = (agent: RoundtableAgent) => (e: React.PointerEvent<HTMLElement>) => {
    if (!supportsHover) return
    const el = e.currentTarget
    if (hoverTimerRef.current) window.clearTimeout(hoverTimerRef.current)
    hoverTimerRef.current = window.setTimeout(() => openTooltip(agent, el), 80)
  }

  const onLeave = () => {
    if (hoverTimerRef.current) window.clearTimeout(hoverTimerRef.current)
    closeTooltip()
  }

  const onActivate = (agent: RoundtableAgent) => (e: React.PointerEvent<HTMLElement>) => {
    const pointerType = (e as unknown as { pointerType?: string }).pointerType
    if (!supportsHover || pointerType === 'touch') {
      setModalAgent(agent)
      closeTooltip()
      return
    }
  }

  const isActive = (name: string) => props.activeSpeaker && props.activeSpeaker === name

  return (
    <div className="glass-card rounded-2xl p-4 md:p-6 border border-white/10">
      <div className="flex items-center justify-between mb-4">
        <div className="space-y-1">
          <div className="text-xs text-neon-blue font-mono uppercase tracking-widest">Roundtable</div>
          <div className="text-white font-display text-lg">圆桌席位</div>
        </div>
        <div className="text-xs text-white/40">悬停或点按头像查看详情</div>
      </div>

      <div className="relative mx-auto aspect-square w-full max-w-[360px]">
        <motion.div
          className="absolute inset-10 rounded-full bg-gradient-to-br from-white/5 via-surface/40 to-white/5 border border-white/10 shadow-[0_0_60px_rgba(168,85,247,0.08)]"
          animate={{ rotate: 360 }}
          transition={{ duration: 40, repeat: Infinity, ease: 'linear' }}
        />
        <motion.div
          className="absolute inset-[38%] rounded-full bg-gradient-to-br from-neon-purple/20 via-neon-blue/10 to-neon-green/10 border border-white/10"
          animate={{ scale: [1, 1.03, 1] }}
          transition={{ duration: 3.8, repeat: Infinity, ease: 'easeInOut' }}
        />

        <div className="absolute left-1/2 top-3 -translate-x-1/2">
          <motion.button
            type="button"
            onPointerEnter={onEnter(circleAgents.host)}
            onPointerLeave={onLeave}
            onPointerDown={onActivate(circleAgents.host)}
            className={`relative w-14 h-14 rounded-full border backdrop-blur-xl flex items-center justify-center ${
              isActive(circleAgents.host.name)
                ? 'border-neon-purple/60 bg-neon-purple/20 shadow-[0_0_28px_rgba(168,85,247,0.25)]'
                : 'border-white/15 bg-surface/40'
            }`}
          >
            <span className="text-white font-bold">{circleAgents.host.name.slice(0, 1).toUpperCase()}</span>
            <span className="absolute -bottom-5 left-1/2 -translate-x-1/2 text-[10px] text-white/70 whitespace-nowrap">
              主持人
            </span>
          </motion.button>
        </div>

        {circleAgents.rest.map((agent, idx) => {
          const count = circleAgents.rest.length || 1
          const angle = (idx / count) * Math.PI * 2 - Math.PI / 2
          const r = 44
          const x = 50 + Math.cos(angle) * r
          const y = 50 + Math.sin(angle) * r
          const active = isActive(agent.name)

          return (
            <div
              key={agent.id}
              className="absolute"
              style={{
                left: `${x}%`,
                top: `${y}%`,
                transform: 'translate(-50%, -50%)',
              }}
            >
              <motion.button
                type="button"
                onPointerEnter={onEnter(agent)}
                onPointerLeave={onLeave}
                onPointerDown={onActivate(agent)}
                className={`relative w-12 h-12 md:w-14 md:h-14 rounded-full border backdrop-blur-xl flex items-center justify-center transition-colors ${
                  active
                    ? 'border-neon-green/60 bg-neon-green/15 shadow-[0_0_28px_rgba(0,255,157,0.18)]'
                    : 'border-white/15 bg-surface/40 hover:bg-white/5'
                }`}
                animate={{ y: [0, -2, 0] }}
                transition={{ duration: 2.8 + (idx % 3) * 0.25, repeat: Infinity, ease: 'easeInOut' }}
              >
                <span className="text-white/90 font-semibold">{agent.name.slice(0, 1).toUpperCase()}</span>
                <span className="absolute -bottom-5 left-1/2 -translate-x-1/2 text-[10px] text-white/60 whitespace-nowrap max-w-20 overflow-hidden text-ellipsis">
                  {agent.name}
                </span>
              </motion.button>
            </div>
          )
        })}
      </div>

      {tooltip && supportsHover && (
        <div
          className="fixed z-50 pointer-events-none"
          style={{
            left: Math.min(tooltip.rect.left, window.innerWidth - 360),
            top: Math.max(12, tooltip.rect.bottom + 10),
            width: 340,
          }}
        >
          <div className="glass-card rounded-2xl p-4 border border-white/10 shadow-[0_18px_80px_rgba(0,0,0,0.55)]">
            <div className="flex items-center justify-between mb-3">
              <div className="text-white font-semibold">{tooltip.agent.name}</div>
              <div className="text-[10px] uppercase tracking-widest text-white/50">{tooltip.agent.kind}</div>
            </div>
            <AgentDetails agent={tooltip.agent} />
          </div>
        </div>
      )}

      {modalAgent && (
        <div className="fixed inset-0 z-50 flex items-end md:items-center justify-center">
          <div className="absolute inset-0 bg-black/60" onClick={() => setModalAgent(null)} />
          <div className="relative w-full md:w-[640px] max-h-[85vh] md:max-h-[80vh] mx-3 md:mx-6 mb-3 md:mb-0">
            <div className="glass-card rounded-2xl border border-white/10 shadow-[0_18px_100px_rgba(0,0,0,0.65)] overflow-hidden">
              <div className="flex items-center justify-between p-4 border-b border-white/10 bg-surface/40">
                <div>
                  <div className="text-white font-semibold">{modalAgent.name}</div>
                  <div className="text-xs text-white/50 uppercase tracking-widest">{modalAgent.kind}</div>
                </div>
                <button
                  type="button"
                  onClick={() => setModalAgent(null)}
                  className="p-2 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-white/80"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
              <div className="p-4 overflow-auto">
                <AgentDetails agent={modalAgent} />
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

