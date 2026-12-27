# HeliumDriver: look at the hardware, recommend packages that match it
import re, subprocess, glob, os
def out(c,t=60):
    try: return subprocess.run(c,shell=True,capture_output=True,text=True,timeout=t).stdout
    except Exception: return ''
def pci():
    devs=[]
    for blk in re.split(r'\n(?=\S)',out('lspci -nnk')):
        m=re.match(r'\S+ (.*?) \[(\w{4})\]: (.*?) \[(\w{4}):(\w{4})\]',blk)
        if not m: continue
        drv=re.search(r'Kernel driver in use: (\S+)',blk)
        devs.append(dict(kind=m[2],name=m[3],vendor=m[4],driver=drv[1] if drv else None))
    return devs
def nvidia_versions():
    """ubuntu-drivers knows which NVIDIA branch suits this exact card"""
    found=re.findall(r'driver\s*:\s*(nvidia-driver-\S+)(.*)',out('ubuntu-drivers devices 2>/dev/null'))
    rec=next((p for p,r in found if 'recommended' in r),None)
    return rec,[p for p,_ in found]
def recommend():
    """list of dicts: title, detail, packages"""
    res=[]; devs=pci()
    for d in devs:
        v,k=d['vendor'],d['kind']; now=f"Driver in use: {d['driver'] or 'none'}"
        if k.startswith('03'):                                   # display controller
            if v=='10de':
                rec,all_=nvidia_versions()
                res.append(dict(title=d['name'],detail=now+(f". Recommended for this card: {rec}. Also available: {', '.join(p for p in all_ if p!=rec) or 'none'}" if rec else '. Update the package list to get a recommendation.'),packages=[rec] if rec else []))
            elif v=='1002': res.append(dict(title=d['name'],detail=now+'. AMD uses the open amdgpu driver with Mesa.',packages=['linux-firmware-amd-graphics','mesa-vulkan-drivers','mesa-va-drivers']))
            elif v=='8086': res.append(dict(title=d['name'],detail=now+'. Intel uses the built-in driver with Mesa and VA-API.',packages=['linux-firmware-intel-graphics','mesa-vulkan-drivers','intel-media-va-driver']))
            elif v in ('15ad',): res.append(dict(title=d['name'],detail=now+'. VMware virtual machine.',packages=['open-vm-tools']))
            elif v in ('80ee',): res.append(dict(title=d['name'],detail=now+'. VirtualBox virtual machine.',packages=['virtualbox-guest-utils']))
            elif v in ('1af4','1b36','1234'): res.append(dict(title=d['name'],detail=now+'. QEMU/KVM virtual machine.',packages=['qemu-guest-agent','spice-vdagent']))
        elif k=='0280':                                          # wireless
            fw={'8086':'linux-firmware-intel-wireless','10ec':'linux-firmware-realtek','14c3':'linux-firmware-mediatek',
                '168c':'linux-firmware-qualcomm-wireless','17cb':'linux-firmware-qualcomm-wireless','14e4':'linux-firmware-broadcom-wireless'}.get(v)
            pk=[fw] if fw else ['linux-firmware']
            if v=='14e4' and not d['driver']: pk.append('bcmwl-kernel-source')
            res.append(dict(title=d['name'],detail=now+'. Wi-Fi adapter.',packages=pk))
    cpu=open('/proc/cpuinfo').read()
    if 'GenuineIntel' in cpu: res.append(dict(title='Intel processor',detail='CPU microcode updates.',packages=['intel-microcode']))
    if 'AuthenticAMD' in cpu: res.append(dict(title='AMD processor',detail='CPU microcode updates.',packages=['amd64-microcode']))
    for r in res:
        r['missing']=[p for p in r['packages'] if 'ok installed' not in out(f'dpkg -s {p} 2>/dev/null | grep ^Status')]
    return res
