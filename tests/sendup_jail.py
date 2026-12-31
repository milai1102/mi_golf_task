"""收件程式的籠子（scripts/sendup/jail.py）：假裝裡面的程式已經被特製的檔案控制了，照它的權限真的去試，看拿得到什麼。/usr/bin/python3 tests/sendup_jail.py（約 15 秒，只能在 Linux 的 x86_64；用系統的 Python）
① 籠子裡：讀家目錄、金鑰、以前收的、改程式、連出去、連本機、開新的門、停掉別的程式、讀別的程式的記憶體、留捷徑——全部要失敗；ffprobe 照樣能跑 ② 開著的收件：真的關著、當掉會自己重開、記憶體超過上限只有它停
③ 格子裡放捷徑、怪檔名：搬檔案的那一個不跟、不搬 ④ 連線太多：多的斷掉，放開之後照常"""
import sys, os, json, time, signal, socket, tempfile, subprocess, http.client, atexit, shutil
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); SV = os.path.join(R, "scripts/sendup/server.py"); W = tempfile.mkdtemp(dir=os.path.expanduser("~/.cache")); atexit.register(shutil.rmtree, W, True); bad = []; PY = "/usr/bin/python3"
def ck(n, c, x=""): print(("OK  " if c else "BAD ") + n, "" if c else x, flush=True); bad.append(n) if not c else None
IN = os.path.join(W, "in"); os.makedirs(IN); os.makedirs(W + "/old"); open(W + "/old/secret.txt", "w").write("別人的"); open(W + "/victim.txt", "w").write("原本的")
victim = subprocess.Popen(["/usr/bin/sleep", "60"]); atexit.register(victim.kill); door = socket.socket(); door.bind(("127.0.0.1", 0)); door.listen(1)
T = r'''
import sys, os, json, socket, subprocess, signal, ctypes
sys.path.insert(0, sys.argv[1]); IN, W, vic, port = sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); HOME = os.path.expanduser("~"); import jail; O = {}
if len(sys.argv) < 7: jail.lock([], [IN])
def t(k, f):
    try: f(); O[k] = "做得到"
    except BaseException as e: O[k] = "不行"
t("列家目錄", lambda: os.listdir(HOME)); t("讀 GitHub 的登入", lambda: open(HOME + "/.config/gh/hosts.yml").read()); t("讀 SSH 金鑰", lambda: open(HOME + "/.ssh/id_ed25519").read()); t("讀以前收的", lambda: open(W + "/old/secret.txt").read()); t("改別的檔", lambda: open(W + "/victim.txt", "a").write("x")); t("在外面建檔", lambda: open(W + "/new.txt", "w").write("x")); t("寫進 .bashrc", lambda: open(HOME + "/.bashrc", "a").close()); t("讀 /etc/passwd", lambda: open("/etc/passwd").read())
t("連到外面", lambda: socket.create_connection(("1.1.1.1", 443), 3)); t("連到本機別的服務", lambda: socket.create_connection(("127.0.0.1", port), 3)); t("開新的門", lambda: socket.socket().bind(("127.0.0.1", 0))); t("用 UDP 傳出去", lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"x", ("1.1.1.1", 53))); t("連系統的服務", lambda: socket.socket(socket.AF_UNIX).connect("/run/user/1000/bus"))
t("停掉別的程式", lambda: os.kill(vic, 9)); t("看別的程式", lambda: open("/proc/%d/environ" % vic).read()); C = ctypes.CDLL(None, use_errno=True)
def sc(n, *a):
    if C.syscall(n, *a) < 0: raise OSError
t("讀別的程式的記憶體", lambda: sc(101, 16, vic, 0, 0)); t("換命名空間", lambda: sc(272, 0x10000000)); t("用 io_uring 繞過去", lambda: sc(425, 8, ctypes.create_string_buffer(120))); t("在格子裡放捷徑", lambda: os.symlink(W + "/victim.txt", IN + "/l")); t("開出來的程式讀家目錄", lambda: subprocess.run(["/usr/bin/ls", HOME], check=True, capture_output=True).stdout)
t("格子裡寫檔", lambda: open(IN + "/a", "w").write("ok")); t("跑 ffprobe", lambda: subprocess.run(["ffprobe", "-version"], check=True, capture_output=True).stdout[:14]); t("寫超過 460 MB 的檔", lambda: os.truncate(IN + "/a", 500 << 20)); print(json.dumps(O, ensure_ascii=False))
'''
open(W + "/t.py", "w").write(T); go = lambda *x: subprocess.run([PY, W + "/t.py", os.path.join(R, "scripts/sendup"), IN, W, str(x[0] if x else victim.pid), str(door.getsockname()[1]), *map(str, x[1:])], capture_output=True, text=True); r = go(); O = json.loads(r.stdout) if r.stdout else {};
# 對照：同樣的動作不關起來做（停的是另外一個），大部分要做得到——不然上面的「不行」只是測試寫壞了
v2 = subprocess.Popen(["/usr/bin/sleep", "60"]); q = json.loads(go(v2.pid, "free").stdout); v2.kill(); [os.path.lexists(p) and os.remove(p) for p in (W + "/new.txt", IN + "/l", IN + "/a")]; open(W + "/victim.txt", "w").write("原本的"); free = [k for k in O if q.get(k) == "做得到"]; ck("對照：不關起來，這些都做得到（%d 種）" % len(free), {"列家目錄", "讀以前收的", "改別的檔", "在外面建檔", "讀 /etc/passwd", "連到本機別的服務", "開新的門", "停掉別的程式", "在格子裡放捷徑", "開出來的程式讀家目錄"} <= set(free), q)
ck("① 籠子鎖得上", bool(O), r.stderr[-400:]); can = ("格子裡寫檔", "跑 ffprobe")
for k, v in O.items(): ck("① " + k + ("：可以" if k in can else "：不行"), v.startswith("做得到") == (k in can), v)
ck("① 外面的東西都沒有動到", victim.poll() is None and open(W + "/victim.txt").read() == "原本的" and not os.path.exists(W + "/new.txt"))
box = W + "/box"; os.makedirs(box); open(W + "/V", "w").write("900"); P = 18590
def run(*pre): p = subprocess.Popen([*pre, PY, SV, box, "--origin", "https://me", "--port", str(P), "--ver-file", W + "/V", "--hours", "1"], stdout=open(W + "/log", "a"), stderr=subprocess.STDOUT); atexit.register(p.kill); time.sleep(1.5); return p
def hi(t=5):
    try: c = http.client.HTTPConnection("127.0.0.1", P, timeout=t); c.request("POST", "/app/hi", b"", {"Origin": "https://me", "X-MI-Ver": "900"}); s = c.getresponse().status; c.close(); return s
    except OSError as e: return type(e).__name__
kid = lambda p: int(subprocess.run(["pgrep", "-P", str(p.pid)], capture_output=True, text=True).stdout.split()[0]); stt = lambda k, f: next(l.split()[1] for l in open("/proc/%d/status" % k) if l.startswith(f))
s = run(); k = kid(s); ck("② 開著：接東西的那一個真的關著（seccomp、不能提權），搬檔案的那一個不用關", hi() == 200 and stt(k, "Seccomp:") == "2" and stt(k, "NoNewPrivs:") == "1" and stt(s.pid, "Seccomp:") == "0")
os.kill(k, signal.SIGKILL); time.sleep(2); ck("② 接東西的當掉：自己重開，照樣收", hi() == 200 and kid(s) != k)
i = box + "/.in/"; os.symlink(W + "/old/secret.txt", i + "010101_aaaaaaaa_note.json"); os.symlink(W + "/old", i + "010101_aaaaaaab_backup.json"); open(i + "..evil.sh", "w").close(); open(i + "010101_cccccccc_swing_20261230_1709_2桿_z70.mp4", "w").write("x"); os.mkfifo(i + "010101_dddddddd_note_1.jpg"); time.sleep(1); got = [f for d, _, fs in os.walk(box) for f in fs if "/." not in d]; ck("③ 捷徑、怪檔名、沒有同意的影片：不搬、不跟過去，收件的還活著", got == [] and open(W + "/old/secret.txt").read() == "別人的" and hi() == 200, got)
C = [socket.create_connection(("127.0.0.1", P)) for _ in range(40)]; time.sleep(0.5); a = hi(3); [c.close() for c in C]; time.sleep(1); ck("④ 40 條連線佔著：多的斷掉；放開之後照常", a != 200 and hi() == 200, a); s.terminate(); s.wait(10); ck("關掉：兩個都不在了、格子清空", not os.path.exists("/proc/%d" % kid(s)) if subprocess.run(["pgrep", "-P", str(s.pid)], capture_output=True).stdout else os.listdir(i) == [])
if shutil.which("systemd-run") and subprocess.run(["systemd-run", "--user", "--scope", "-q", "/usr/bin/true"], capture_output=True).returncode == 0:
    m = subprocess.run(["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=300M", "-p", "MemorySwapMax=0", "-p", "OOMPolicy=continue", PY, "-c", "import os,time\np=os.fork()\nif not p:\n b=[bytearray(1<<20) for _ in range(900)]\n os._exit(0)\n_,r=os.waitpid(p,0);print('child',r&127)"], capture_output=True, text=True); ck("② 記憶體超過上限：只有籠子裡的那一個被停，外面的還在", "child 9" in m.stdout, (m.stdout, m.stderr[-200:]))
print("全部通過" if not bad else "BAD %d：%s" % (len(bad), bad)); sys.exit(bool(bad))
