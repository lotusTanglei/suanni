import os
import argparse
from dotenv import load_dotenv
from colorama import init, Fore, Style
from app.graph import build_graph
from app.core.llm_factory import get_config, LLMConfigError

init(autoreset=True)

def print_banner():
    banner = f"""
{Fore.CYAN}{Style.BRIGHT}==================================================
        🚀 AI 圆桌会议系统 (Multi-Agent Roundtable) 
=================================================={Style.RESET_ALL}
    """
    print(banner)

def parse_arguments():
    parser = argparse.ArgumentParser(description='AI圆桌会议系统')
    parser.add_argument('topic', nargs='?', help='讨论议题')
    parser.add_argument('--mode', '-m', choices=['participant', 'observer'], 
                       default='observer', help='参与模式: participant(参会者) 或 observer(旁观者)')
    parser.add_argument('--turns', '-t', type=int, default=10, 
                       help='最大讨论轮数 (默认: 10)')
    return parser.parse_args()

def main():
    load_dotenv()

    try:
        get_config()
    except Exception as e:
        print(f"{Fore.RED}配置加载失败: {e}{Style.RESET_ALL}")
        return

    args = parse_arguments()

    print_banner()
    
    if args.topic:
        topic = args.topic
        print(f"{Fore.GREEN}议题: {topic}{Style.RESET_ALL}")
    else:
        topic = input(f"{Fore.YELLOW}请输入你想讨论的议题 (例如: AI是否会取代程序员?): {Style.RESET_ALL}")
    
    human_mode = args.mode
    max_turns = args.turns
    
    if not args.topic:
        while True:
            mode = input(f"{Fore.YELLOW}你希望作为参会者(p)还是旁观者(o)参与？[p/o]: {Style.RESET_ALL}").strip().lower()
            if mode in ['p', 'o']:
                human_mode = "participant" if mode == 'p' else "observer"
                break
            print(f"{Fore.RED}无效输入，请输入 'p' 或 'o'。{Style.RESET_ALL}")
            
        try:
            max_turns_str = input(f"{Fore.YELLOW}请输入期望的最大讨论轮次 (默认: 10): {Style.RESET_ALL}").strip()
            max_turns = int(max_turns_str) if max_turns_str else 10
        except ValueError:
            print(f"{Fore.RED}无效的数字，使用默认值 10。{Style.RESET_ALL}")
            max_turns = 10
    else:
        print(f"{Fore.GREEN}参与模式: {'参会者' if human_mode == 'participant' else '旁观者'}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}最大轮数: {max_turns}{Style.RESET_ALL}")

    app = build_graph()
    
    initial_state = {
        "topic": topic,
        "human_mode": human_mode,
        "max_turns": max_turns,
        "current_turn": 0,
        "messages": [],
        "next_speaker": ""
    }
    
    print(f"\n{Fore.GREEN}会议准备就绪，正在生成参会者名单...{Style.RESET_ALL}")
    
    try:
        for event in app.stream(initial_state, {"recursion_limit": 100}):
            pass
    except LLMConfigError as e:
        print(f"\n{Fore.RED}模型配置错误: {e}{Style.RESET_ALL}")
    except Exception as e:
        print(f"\n{Fore.RED}会议执行过程中发生错误: {e}{Style.RESET_ALL}")

if __name__ == "__main__":
    main()
