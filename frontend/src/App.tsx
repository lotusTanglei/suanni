import { useStore } from './store/useStore'
import Lobby from './components/Lobby'
import LiveRoom from './components/LiveRoom'
import ReportView from './components/ReportView'
import LLMManager from './components/LLMManager'

function App() {
  const status = useStore((state) => state.status)
  const view = useStore((state) => state.view)

  return (
    <div className="min-h-screen bg-background relative overflow-hidden font-sans">
      {/* Dynamic Background */}
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] bg-neon-purple/10 blur-[120px] rounded-full mix-blend-screen animate-pulse" />
        <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] bg-neon-blue/10 blur-[120px] rounded-full mix-blend-screen animate-pulse" style={{ animationDelay: '2s' }} />
        <div className="absolute top-[30%] right-[20%] w-[30%] h-[30%] bg-neon-green/5 blur-[100px] rounded-full mix-blend-screen" />
      </div>

      <div className="relative z-10 h-screen w-full flex items-center justify-center p-4 sm:p-8">
        {status === 'idle' && (view === 'llms' ? <LLMManager /> : <Lobby />)}
        {(status === 'recruiting' || status === 'discussing' || status === 'waiting_human' || status === 'summarizing') && <LiveRoom />}
        {status === 'finished' && <ReportView />}
      </div>
    </div>
  )
}

export default App
