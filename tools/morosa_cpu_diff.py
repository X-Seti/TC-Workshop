#this belongs in tools/morosa_cpu_diff.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Morosa CPU Check Against Musashi.

"""
Morosa CPU Check - runs random single instructions on both cores and lists register or memory differences.
"""

##Usage - python3 tools/morosa_cpu_diff.py SEED COUNT [LINES_HEX] [OPCODE_HEX]
##Needs machine68k (amitools). Memory-indirect and BCD cases show noise.

import os, sys, random, collections
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import machine68k as m
from apps.core.morosa_cpu import CPU, Bus, ExcVector, IllegalInstruction, CpuStop
R=m.Register
W0=0x10000; WN=0x800
seed=int(sys.argv[1]) if len(sys.argv)>1 else 1
N=int(sys.argv[2]) if len(sys.argv)>2 else 20000
FORCE=int(sys.argv[4],16) if len(sys.argv)>4 else 0
lines=[int(x,16) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else None
rnd=random.Random(seed)
MODEL=int(os.environ.get('MODEL','68020'))
mach=m.Machine(getattr(m.CPUType,'M%d'%MODEL),1024); mem=mach.mem; mc=mach.cpu
bus=Bus(1024*1024); cpu=CPU(bus,MODEL); bus.strict=False
def _be(e, start, op):
    raise e
cpu.bus_error=_be
mem.w32(0,0x80000); mem.w32(4,0x1000); bus.w32(0,0x80000); bus.w32(4,0x1000)
def rv():
    k=rnd.random()
    if k<.25: return rnd.randrange(0,16)
    if k<.4: return rnd.choice([0xFF,0x7F,0x80,0x7FFF,0x8000,0xFFFF,0x7FFFFFFF,0x80000000,0xFFFFFFFF,1])
    return rnd.getrandbits(32)
bad=collections.Counter(); ex=collections.Counter(); seen={}
tot=0
for it in range(N):
    line=rnd.choice(lines) if lines else rnd.randrange(16)
    op=(line<<12)|rnd.getrandbits(12)
    if FORCE: op=FORCE
    if (op&0xF1C0) in (0x4180,0x4100) or (op&0xFFC0) in (0x46C0,0x4800) or ((op>>12) in (8,0xC) and (op&0x1F0)==0x100): continue
    if op==0x4E72 or op==0x4E70 or (op>>12)==0xF and not FORCE: continue
    words=[op]+[rnd.getrandbits(16) for _ in range(4)]
    w1=words[1]
    if w1&0x100:
        if rnd.random()<.6: w1&=~0x100
        else:
            w1=(w1&0xFF8F)|(rnd.choice([2,3])<<4); w1&=~0x08
            if w1&0x40: w1&=~0x07
            elif (w1&7)==4: w1&=~0x07
            elif (w1&7)>=5: w1=(w1&~0x07)|rnd.choice([1,2,3,5,6,7])&0x7
            if (w1&7)==4: w1&=~7
            if w1&0x40 and True: w1&=~7
        words[1]=w1
    # random state
    data=bytes(rnd.getrandbits(8) for _ in range(WN))
    d=[rv() for _ in range(8)]
    a=[W0+0x200+rnd.randrange(-0x100,0x100)*1 for _ in range(7)]
    a=[x&~1 if rnd.random()<(1 if MODEL<68020 else .8) else x for x in a]
    sp=0x8000+0x100
    ccr=rnd.getrandbits(5)
    cpu.stopped=False
    # install
    mem.w_block(W0,data) if hasattr(mem,'w_block') else None
    bus.ram[W0:W0+WN]=data
    for q in range(0x7F00,0x8200,4): mem.w32(q,0); bus.w32(q,0)
    for q in range(0x3000,0x3010,2): pass
    for i,w in enumerate(words):
        mem.w16(0x1000+2*i,w); bus.w16(0x1000+2*i,w)
    # clear exception vectors to point to 0x2000 (a stop-like location)
    for vec in range(2,64):
        mem.w32(vec*4,0x3000); bus.w32(vec*4,0x3000)
    mem.w16(0x3000,0x4E71); bus.w16(0x3000,0x4E71)
    for i in range(8):
        mc.w_reg(getattr(R,f'D{i}'),d[i]); cpu.d[i]=d[i]
    for i in range(7):
        mc.w_reg(getattr(R,f'A{i}'),a[i]); cpu.a[i]=a[i]
    mc.w_reg(R.USP,0x7000); mc.w_reg(R.A7,sp); cpu.a[7]=sp
    cpu.s=1; cpu.m=0; cpu.t=0; cpu.im=0; cpu.sp={'u':0x7000,'i':sp,'m':0x6000}; cpu.vbr=0
    mc.w_sr(0x2000|ccr); cpu.set_ccr(ccr)
    mc.w_pc(0x1000); cpu.pc=0x1000
    try:
        mach.execute if False else None
        mc.execute(1)
        ref_exc = mc.r_pc()==0x3000
    except Exception as e:
        continue
    ref_pc=mc.r_pc()
    try:
        cpu.step()
        my_exc = cpu.pc==0x3000
        my_err=None
    except Exception as e:
        if type(e).__name__=='BusError': continue
        my_exc=None; my_err=repr(e)
    tot+=1
    key=f"{op:04x}"
    if my_err:
        bad['crash:'+my_err[:60]]+=1; seen.setdefault('crash:'+my_err[:60],(op,words)); continue
    if ref_exc or my_exc:
        if ref_exc!=my_exc:
            ex[(op>>12,'ref' if ref_exc else 'mine')]+=1
            seen.setdefault(('exc',op>>12,'ref' if ref_exc else 'mine',op & 0xFFC0),(op,words))
        continue
    diffs=[]
    for i in range(8):
        if mc.r_reg(getattr(R,f'D{i}'))!=cpu.d[i]: diffs.append(f'D{i}')
        if mc.r_reg(getattr(R,f'A{i}'))!=cpu.a[i]: diffs.append(f'A{i}')
    mask=0x1F
    if ((op>>12)==8 or (op>>12)==0xC) and (op&0x1F0)==0x100 or (op&0xFFC0)==0x4800: mask=0x15
    if (op>>12)==8 and (op&0xC0)==0xC0: mask=0x1F if not (mc.r_sr()&2) else 2
    if (mc.r_sr()&mask)!=(cpu.ccr&mask): diffs.append(f'CCR ref={mc.r_sr()&0x1F:05b} me={cpu.ccr:05b}')
    if ref_pc!=cpu.pc: diffs.append(f'PC ref={ref_pc:x} me={cpu.pc:x}')
    refmem=bytes(mem.r8(W0+i) for i in range(WN))
    if refmem!=bytes(bus.ram[W0:W0+WN]): diffs.append('MEM')
    if diffs:
        k=(op>>12, ' '.join(diffs)[:50])
        bad[k]+=1
        seen.setdefault(k,(op,words,d,a,ccr))
print("tot",tot,"mismatch",sum(v for k,v in bad.items()),"excdiff",sum(ex.values()))
for k,v in bad.most_common(25):
    s=seen[k]; print(v,k,[hex(w) for w in s[1]] if len(s)>1 else s)
for k,v in ex.most_common(12): print('EXC',v,k,[hex(w) for w in seen[('exc',k[0],k[1],0)][1]] if ('exc',k[0],k[1],0) in seen else '')
