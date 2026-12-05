#!/usr/bin/env python3
"""Big, colored phase display + beeps for physical_ai_server data collection.

  [Enter]      finish this episode early (save) and go to RESET
  r + [Enter]  re-record the current episode (discard it)
  f + [Enter]  finish everything (stop the whole session)
"""
import subprocess, threading, time, sys
import rclpy
from rclpy.node import Node
from physical_ai_interfaces.msg import TaskStatus, TaskInfo
from physical_ai_interfaces.srv import SendCommand

RESET_, BOLD = "\033[0m", "\033[1m"
def col(code): return f"\033[{code}m"
GREEN, YELLOW, BLUE, RED, GREY = col("1;97;42"), col("1;30;103"), col("1;97;44"), col("1;97;41"), col("1;97;100")

# phase: (color, title, instruction, beep sequence)
PHASES = {
    1: (BLUE,   "준비 중",      "로봇: 접힌 자세 / 장신구: 매트 위에 놓기 / 리더 잡을 준비 (아직 움직이지 마세요)", [(500, 0.15)]),
    2: (YELLOW, "리셋 시간",    "리더를 움직이지 마세요! 걸린 장신구를 빼서 매트의 새 위치에 놓으세요", [(440, 0.25), (440, 0.25)]),
    3: (GREEN,  "시연 중",      "지금 리더를 움직이세요! 장신구를 집어 파란 가지에 걸고, 팔을 접은 뒤 Enter", [(988, 0.5)]),
    4: (RED,    "저장 중",      "움직이지 말고 잠시 기다리세요", [(660, 0.15)]),
    5: (GREY,   "정지됨",       "수집이 멈췄습니다", [(330, 0.6)]),
}

FLOW = [(1, "준비"), (3, "시연"), (4, "저장"), (2, "리셋")]
CLEAR = "\033[2J\033[H"

def flow_line(active):
    parts = []
    for ph, name in FLOW:
        c = PHASES[ph][0]
        parts.append(f"{c} ▶ {name} {RESET_}" if ph == active else f" {name} ")
    return "   →   ".join(parts) + "   → (다음 에피소드: 시연 → 저장 → 리셋 …)"

LEGEND = (f"{BOLD}[수집 흐름]{RESET_}\n"
          f"  {PHASES[1][0]} 준비 {RESET_} 처음 1번만. 자세·장신구 배치\n"
          f"  {PHASES[3][0]} 시연 {RESET_} 소리: 높은 삐(길게). 리더를 움직여 장신구를 거세요. 끝나면 팔을 접고 Enter\n"
          f"  {PHASES[4][0]} 저장 {RESET_} 소리: 짧은 삐. 움직이지 말고 대기\n"
          f"  {PHASES[2][0]} 리셋 {RESET_} 소리: 낮은 삐 두 번. 리더는 가만히, 장신구를 빼서 새 위치에 놓기\n")

def beep(seq):
    for f, d in seq:
        subprocess.run(["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-t", str(d),
                        "-f", "lavfi", "-i", f"sine=frequency={f}:duration={d}"], check=False)
        time.sleep(0.12)

class PhaseBeep(Node):
    def __init__(self):
        super().__init__("phase_beep")
        self.last_key = None
        self.latest = None
        self.cli = self.create_client(SendCommand, "/task/command")
        self.create_subscription(TaskStatus, "/task/status", self.cb, 10)
        self.create_timer(1.0, self.tick)
        threading.Thread(target=self.keys, daemon=True).start()
        print(CLEAR + f"{BOLD}phase_beep 준비됨{RESET_}  [Enter]=에피소드 일찍 끝내기   r+Enter=다시 찍기   f+Enter=전체 종료\n", flush=True)
        print(LEGEND, flush=True)
        print("지금은 수집 시작 전입니다. 시작되면 단계가 이 화면에 크게 표시됩니다.\n", flush=True)

    def cb(self, m):
        self.latest = (m, time.time())
        key = (m.phase, m.current_episode_number)
        if key == self.last_key:
            return
        self.last_key = key
        c, title, instr, seq = PHASES.get(m.phase, (GREY, f"phase {m.phase}", "", []))
        total = m.task_info.num_episodes
        bar = "=" * 78
        print(CLEAR + flow_line(m.phase) + "\n", flush=True)
        print(f"{bar}\n{c} 에피소드 {m.current_episode_number} / {total}  |  {title} {RESET_}\n{BOLD}{instr}{RESET_}\n{bar}", flush=True)
        threading.Thread(target=beep, args=(seq,), daemon=True).start()

    def tick(self):
        if not self.latest or time.time() - self.latest[1] > 3.0:
            sys.stdout.write("\r" + f"{GREY} 대기 중 {RESET_} 수집 시작 전 (또는 수집이 끝남)                          ")
            sys.stdout.flush()
            return
        m, t = self.latest
        c, title, _, _ = PHASES.get(m.phase, (GREY, "", "", []))
        left = max(0, int(m.total_time) - int(m.proceed_time)) if m.total_time else 0
        line = f"{c} {title} {RESET_} 남은 시간 {left:3d}초   (에피소드 {m.current_episode_number}/{m.task_info.num_episodes})"
        sys.stdout.write("\r" + line + "   ")
        sys.stdout.flush()

    def send(self, command, name):
        req = SendCommand.Request()
        req.command = command
        ti = TaskInfo()
        ti.task_instruction = ["x"]     # one instruction => MOVE_TO_NEXT means "early save"
        req.task_info = ti
        if not self.cli.wait_for_service(timeout_sec=2.0):
            print("\n  /task/command 서비스가 없습니다", flush=True); return
        fut = self.cli.call_async(req)
        fut.add_done_callback(lambda f: print(f"\n  -> {name}: {f.result().message}", flush=True))

    def keys(self):
        for line in sys.stdin:
            s = line.strip().lower()
            if s == "":
                self.send(SendCommand.Request.MOVE_TO_NEXT, "일찍 끝내기")
            elif s == "r":
                self.send(SendCommand.Request.RERECORD, "다시 찍기")
            elif s == "f":
                self.send(SendCommand.Request.FINISH, "전체 종료")

def main():
    rclpy.init()
    rclpy.spin(PhaseBeep())

if __name__ == "__main__":
    main()
