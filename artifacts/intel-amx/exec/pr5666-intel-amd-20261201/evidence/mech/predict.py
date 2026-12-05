#!/usr/bin/env python3
"""Computed place of the kernel stack pointer and of the work arrays, modulo 4096, for one program file, one kernel
and a list of glibc settings. All inputs are read from files or measured on the agent machine:
  used        static TLS used at start (static_tls.py, with the library files of the agent machine)
  2496        sizeof(struct pthread), glibc 2.35-0ubuntu3.14 (_thread_db_sizeof_pthread of libc.so.6)
  152, 24     frames of start_thread (libc.so.6) and execute_native_thread_routine (libstdc++.so.6.0.30), plus three
              return addresses (start_thread, the routine, _M_run): 152 + 24 + 24 = 200 bytes below the stack top
  chain       fixed bytes from the entry of _M_run to the entry of the kernel (chain.py + the two frames above the task)
  kernel      6 pushes (48 bytes), frame alignment, frame size, frame bytes of the arrays (listing)
Usage: predict.py"""
def roundup(x, a): return (x + a - 1) // a * a
SPD = 2496
def place(used, opt, chain, align, frame, arrays):
    area = roundup(used + 1152 + opt, 64)
    stacktop = (-SPD - area) % 4096              # the top of the stack mapping is page aligned
    r0 = stacktop - 200                          # rsp at the entry of std::thread::_State_impl::_M_run
    rsp = ((r0 - chain - 48) // align * align - frame) % 4096
    return stacktop % 4096, rsp, [(rsp + a) % 4096 for a in arrays]
CASES = [
    # name, used, chain bytes from _M_run entry to kernel entry, frame alignment, frame, frame bytes of (s_pages, dot_q)
    ("rinzler build M, Muse Glimmer kernel (AMD cell G)", 23016, 1248, 64, 13824, (1472, 9664)),
    ("rinzler build M, llama-3.1-8b kernel (AMD cell L)", 23016, 1072, 64, 10752, (2496,)),
    ("runtron build M, Muse Glimmer kernel (Intel cell glm)", 16808, 1248, 64, 13824, (1472, 9664)),
    ("runtron build M, llama-3.1-8b kernel (Intel cell l8b)", 16808, 1072, 64, 10752, (2496,)),
    ("rinzler build R (PR head), Muse Glimmer kernel", 23016, 1248, 4096, 24576, (6400, 14592)),
    ("runtron build R (PR head), Muse Glimmer kernel", 16808, 1248, 4096, 24576, (6400, 14592)),
]
for name, used, chain, align, frame, arrays in CASES:
    print(name)
    for opt in (512, 1024, 1536, 2048, 2560, 3072, 3584, 3840, 3968, 4096, 4352):
        st, rsp, offs = place(used, opt, chain, align, frame, arrays)
        print("   glibc setting %4d: stack top %4d, stack pointer in the kernel %4d, array offsets %s" % (opt, st, rsp, ", ".join(str(o) for o in offs)))
