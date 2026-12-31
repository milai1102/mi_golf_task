"""把自己關起來：收件程式接外面的東西、檢查影片（ffprobe 是 C 寫的，特製的檔案有機會打中漏洞），所以那一個行程先鎖好才開始接。不用管理員權限（Linux 的 Landlock＋seccomp），鎖了就解不開，它開出來的 ffprobe 也一樣關著。
  看得到的只有：系統的程式庫（唯讀）、收件的格子（可寫）、另外指定的唯讀資料夾。家目錄、金鑰、別人以前傳的都看不到。
  不能做的：自己連出去或另外開門（只能用已經開好的那一個）、對別的程式送訊號或讀它的記憶體、掛載、載入核心程式。
鎖不上就丟 OSError，呼叫的人不可以繼續（tests/sendup_jail.py）。"""
import ctypes, os, platform, resource, struct

C = ctypes.CDLL(None, use_errno=True)
EXEC, WRITE, READ, LIST, RMDIR, RM, MKREG, REFER, TRUNC = 1, 2, 4, 8, 16, 32, 256, 8192, 16384
# x86_64 的系統呼叫：對外連線、開門｜訊號、別的行程｜掛載、換命名空間｜核心
DENY = [41, 42, 49, 50, 53] + [62, 200, 234, 101, 310, 311, 424, 434, 438] + [165, 166, 155, 161, 272, 308, 428, 429, 430, 432, 442] + [175, 176, 313, 321, 298, 323, 425, 426, 427, 248, 249, 250, 246, 320, 169]

def sysc(n, *a):
    C.syscall.restype = ctypes.c_long
    r = C.syscall(ctypes.c_long(n), *a)
    if r < 0: e = ctypes.get_errno(); raise OSError(e, "syscall %d: %s" % (n, os.strerror(e)))
    return r

def files(ro, rw):
    abi = sysc(444, None, ctypes.c_size_t(0), ctypes.c_uint32(1)); bits = {1: 13, 2: 14}.get(abi, 15); allfs = (1 << bits) - 1
    at = struct.pack("<QQ", allfs, 3) if abi >= 4 else struct.pack("<Q", allfs)                                   # 第 4 版起連 TCP 的連出、開門一起鎖
    rs = sysc(444, ctypes.c_char_p(at), ctypes.c_size_t(len(at)), ctypes.c_uint32(0))
    for p, ok in [(x, EXEC | READ | LIST) for x in ro] + [(x, READ | LIST | WRITE | RM | MKREG | TRUNC) for x in rw]:
        if not os.path.exists(p): continue
        fd = os.open(p, os.O_PATH | os.O_CLOEXEC)
        if not os.path.isdir(p): ok &= EXEC | READ | WRITE | TRUNC
        at = struct.pack("<Qi", ok & allfs, fd); sysc(445, ctypes.c_int(rs), ctypes.c_int(1), ctypes.c_char_p(at), ctypes.c_uint32(0)); os.close(fd)
    sysc(446, ctypes.c_int(rs), ctypes.c_uint32(0)); os.close(rs)

def calls():
    I = lambda c, t, f, k: struct.pack("<HBBI", c, t, f, k); n = len(DENY); P = [I(0x20, 0, 0, 4), I(0x15, 1, 0, 0xC000003E), I(0x06, 0, 0, 0x80000000), I(0x20, 0, 0, 0), I(0x35, 0, 1, 0x40000000), I(0x06, 0, 0, 0x50001)]
    P += [I(0x15, n - i, 0, d) for i, d in enumerate(DENY)] + [I(0x06, 0, 0, 0x7FFF0000), I(0x06, 0, 0, 0x50001)]                 # 在名單上的回「不准」，其他照常
    b = ctypes.create_string_buffer(b"".join(P)); f = ctypes.create_string_buffer(struct.pack("<HxxxxxxQ", len(P), ctypes.addressof(b)))
    if C.prctl(22, 2, f, 0, 0): raise OSError(ctypes.get_errno(), "seccomp")

def lock(ro=(), rw=(), fsize=460 << 20, mem=4 << 30):
    if platform.machine() != "x86_64": raise OSError("只支援 x86_64 的 Linux")
    os.environ.clear(); os.environ["PATH"] = "/usr/bin:/bin"
    for r, v in ((resource.RLIMIT_FSIZE, fsize), (resource.RLIMIT_AS, mem), (resource.RLIMIT_CORE, 0), (resource.RLIMIT_NOFILE, 256)): resource.setrlimit(r, (v, v))
    C.prctl(1, 9, 0, 0, 0)                                                                                        # 管它的那一個不在了，自己也停
    if C.prctl(38, 1, 0, 0, 0): raise OSError("no_new_privs")
    files(["/usr", "/lib", "/lib64", "/bin", "/etc/ld.so.cache", "/dev/urandom"] + list(ro), ["/dev/null"] + list(rw)); calls()

if __name__ == "__main__":
    """看別人傳來的檔案時用：python3 jail.py 可寫的資料夾 唯讀的檔或資料夾… -- 指令…（例：先把影片重新編碼一次，再拿乾淨的那一份去分析）"""
    import sys
    i = sys.argv.index("--"); rw, ro, cmd = sys.argv[1], sys.argv[2:i], sys.argv[i + 1:]; os.chdir(rw); lock([os.path.abspath(x) for x in ro], [os.path.abspath(rw)], 4 << 30, 8 << 30); os.execvp(cmd[0], cmd)
