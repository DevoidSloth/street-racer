"""Signal processing: sample playback with continuous pitch, filters, dynamics, amp and cabinet, reverb, mastering."""
import numpy as np, scipy.signal as ss
from numba import njit
SR = 48000; TAPS = 12; PH = 512
def _table():
    t = np.zeros((PH+1, TAPS), np.float32); n = np.arange(TAPS) - (TAPS//2-1)
    for p in range(PH+1):
        x = n - p/PH; w = np.i0(7.0*np.sqrt(np.maximum(0, 1-(x/(TAPS/2))**2)))/np.i0(7.0); h = np.sinc(x)*w; t[p] = h/h.sum()
    return t
TAB = _table()
@njit(fastmath=True, cache=True)
def play(out, src, pos, ratio, gain, gl, gr, hop, start, la, lb, xf, tab):
    """add src into out (N,2). ratio/gain are control curves every `hop` samples. la<lb: crossfaded loop, in source samples"""
    M = src.shape[0]; ch = src.shape[1]; N = out.shape[0]; K = len(gain)-1; T = tab.shape[1]; H = T//2-1; P = tab.shape[0]-1
    for k in range(K):
        r0 = ratio[k]; dr = (ratio[k+1]-r0)/hop; g0 = gain[k]; dg = (gain[k+1]-g0)/hop
        for j in range(hop):
            if lb > la and pos >= lb: pos -= (lb-la)
            i = int(pos); f = pos-i; o = start+k*hop+j
            if i >= M-T: return
            if 0 <= o < N:
                a = 0.; b = 0.; h = tab[int(f*P+.5)]
                for q in range(T):
                    z = i+q-H
                    if 0 <= z < M:
                        a += h[q]*src[z, 0]
                        if ch > 1: b += h[q]*src[z, 1]
                if ch == 1: b = a
                if lb > la and pos > lb-xf:
                    w = (pos-(lb-xf))/xf; z0 = i-int(lb-la); a2 = 0.; b2 = 0.
                    if z0-H >= 0:
                        for q in range(T):
                            a2 += h[q]*src[z0+q-H, 0]
                            if ch > 1: b2 += h[q]*src[z0+q-H, 1]
                        if ch == 1: b2 = a2
                        c = np.cos(w*1.5707963); s = np.sin(w*1.5707963); a = a*c+a2*s; b = b*c+b2*s
                g = g0+dg*j; out[o, 0] += a*g*gl; out[o, 1] += b*g*gr
            pos += r0+dr*j
def biq(kind, f, g=0, q=.707):
    A = 10**(g/40); w = 2*np.pi*min(f, SR*.49)/SR; c = np.cos(w); a = np.sin(w)/(2*q)
    if kind == 'pk': b = [1+a*A, -2*c, 1-a*A]; d = [1+a/A, -2*c, 1-a/A]
    elif kind == 'lp': b = [(1-c)/2, 1-c, (1-c)/2]; d = [1+a, -2*c, 1-a]
    elif kind == 'hp': b = [(1+c)/2, -(1+c), (1+c)/2]; d = [1+a, -2*c, 1-a]
    elif kind == 'bp': b = [a, 0, -a]; d = [1+a, -2*c, 1-a]
    else:
        s = 2*np.sqrt(A)*a
        if kind == 'ls': b = [A*((A+1)-(A-1)*c+s), 2*A*((A-1)-(A+1)*c), A*((A+1)-(A-1)*c-s)]; d = [(A+1)+(A-1)*c+s, -2*((A-1)+(A+1)*c), (A+1)+(A-1)*c-s]
        else: b = [A*((A+1)+(A-1)*c+s), -2*A*((A-1)+(A+1)*c), A*((A+1)+(A-1)*c-s)]; d = [(A+1)-(A-1)*c+s, 2*((A-1)-(A+1)*c), (A+1)-(A-1)*c-s]
    return np.array([b[0], b[1], b[2], d[0], d[1], d[2]])/d[0]
def eq(x, bands):
    """bands: [(kind, freq, gain dB, q)]"""
    if not bands: return x
    return ss.sosfilt(np.array([biq(*b) for b in bands]), x, axis=0).astype(np.float32)
@njit(fastmath=True, cache=True)
def _comp(det, thr, ratio, att, rel, knee):
    g = np.empty_like(det); e = 0.
    for i in range(len(det)):
        d = det[i]-thr; o = 0. if d < -knee else (d*(1/ratio-1) if d > knee else (1/ratio-1)*(d+knee)**2/(4*knee)); e += (o-e)*(att if o < e else rel); g[i] = e
    return g
def comp(x, thr=-20, ratio=3, att=.01, rel=.15, knee=4, mix=1, key=None, sc=None, gain_only=False):
    k = x if key is None else key; m = np.abs(k).max(1) if k.ndim > 1 else np.abs(k)
    if sc: m = np.abs(eq(k.mean(1) if k.ndim > 1 else k, sc))
    w = max(1, int(.002*SR)); m = np.sqrt(np.maximum(ss.lfilter(np.ones(w)/w, 1, m*m), 1e-12)); d = 20*np.log10(m+1e-9)
    g = 10**(_comp(d, thr, ratio, 1-np.exp(-1/(att*SR)), 1-np.exp(-1/(rel*SR)), knee)/20)
    if gain_only: return g
    g = (1-mix)+mix*g; return (x*g[:, None]).astype(np.float32)
def sat(x, drive=1.5, bias=0.):
    y = np.tanh(x*drive+bias)-np.tanh(bias); return (y/drive).astype(np.float32)
def chunks(x, fn, n=SR*20, pad=SR//10):
    out = np.empty_like(x)
    for i in range(0, len(x), n):
        a = max(0, i-pad); b = min(len(x), i+n+pad); y = fn(x[a:b]); out[i:i+n] = y[i-a:i-a+min(n, len(x)-i)]
    return out
def cab(kind='v30'):
    """closed-back 4x12 or open 2x12: magnitude drawn from published responses, minimum phase"""
    P = {'v30': [(20, -30), (60, -9), (85, 0), (115, 3), (180, 0), (400, -3), (800, -2), (1300, 0), (2000, 3), (2700, 6), (3600, 5), (4400, 1), (5200, -9), (6500, -20), (9000, -32), (20000, -60)],
         'open': [(20, -34), (70, -10), (100, 0), (140, 2), (250, 0), (500, -2), (1000, -1), (1800, 2), (2800, 5), (3800, 4), (5000, 0), (6200, -8), (8000, -17), (12000, -30), (20000, -50)],
         'bass': [(20, -14), (40, -2), (60, 1), (120, 1), (300, -2), (700, -1), (1500, 1), (2500, 0), (3500, -6), (5000, -16), (9000, -34), (20000, -60)]}[kind]
    n = 4096; f = np.fft.rfftfreq(n, 1/SR); m = np.interp(np.log(np.maximum(f, 10)), np.log([p[0] for p in P]), [p[1] for p in P])
    m += 1.2*np.sin(np.log(np.maximum(f, 20))*19)+.8*np.sin(np.log(np.maximum(f, 20))*43+1); c = np.fft.irfft(m/20*np.log(10)); w = np.zeros(n); w[0] = 1; w[1:n//2] = 2; w[n//2] = 1
    h = np.fft.irfft(np.exp(np.fft.rfft(c*w))); return (h[:1536]*np.hanning(3072)[1536:]).astype(np.float32)
def amp(x, gain=20, tone=(0, 0, 0), kind='v30', tight=120, level=1, stages=2):
    """guitar amp: tight high-pass, two asymmetric gain stages at 4x rate, tone stack, cabinet. mono in, mono out"""
    m = x.mean(1) if x.ndim > 1 else x; m = eq(m, [('hp', tight, 0, .7), ('pk', 750, 4, .7), ('lp', 7500, 0, .7)])
    def f(s):
        u = ss.resample_poly(s, 4, 1); hp = ss.butter(1, 30/(2*SR), 'high', output='sos'); g = 10**(gain/20)
        for i in range(stages): u = np.tanh(u*(g if i == 0 else 2.2)+.18)-np.tanh(.18); u = ss.sosfilt(hp, u); u = np.where(u > 0, u, .86*u)
        return ss.resample_poly(u, 1, 4)[:len(s)].astype(np.float32)
    m = chunks(m, f); m = eq(m, [('ls', 160, tone[0], .7), ('pk', 650, tone[1], .7), ('hs', 2600, tone[2], .7)]); return (ss.oaconvolve(m, cab(kind))[:len(m)]*level).astype(np.float32)
def ir(rt=(2.6, 2.3, 1.9, 1.0), size=1., pre=.02, seed=1, early=1., build=.025):
    """stereo room response: early reflections, then diffuse noise with its own decay in each band"""
    r = np.random.default_rng(seed); n = int(max(rt)*1.15*SR); t = np.arange(n)/SR; out = np.zeros((n, 2)); edges = [(20, 250), (250, 1000), (1000, 4000), (4000, 16000)]
    base = r.standard_normal((n, 2)); mid = r.standard_normal(n)
    for (lo, hi), T in zip(edges, rt):
        s = ss.butter(2, [lo/(SR/2), hi/(SR/2)], 'band', output='sos'); q = ss.sosfilt(s, base, axis=0); c = ss.sosfilt(s, mid)[:, None]; co = .75 if lo == 20 else .25
        out += (q*np.sqrt(1-co*co)+c*co)*(10**(-3*t/T)*(1-np.exp(-t/build)))[:, None]*{20: .8, 250: 1, 1000: .95, 4000: .7}[lo]
    p = int(pre*SR); y = np.zeros((n+p, 2)); y[p:] = out*.055
    for i in range(26):
        d = (.004+.075*((i+r.random())/26)**1.25)*size; k = int(d*SR); g = early*.5*np.exp(-d*22)*(1 if r.random() < .5 else -1); w = .35+.65*r.random(); s = i % 2
        for c in (0, 1): j = k+int(r.random()*30); L = 24; y[j:j+L, c] += g*(w if c == s else 1-w*.6)*np.hanning(L)/L*4
    y = ss.sosfilt(ss.butter(1, 90/(SR/2), 'high', output='sos'), y, axis=0); return (y/np.sqrt((y**2).sum(0).mean())).astype(np.float32)
def conv(x, h): return np.stack([ss.oaconvolve(x[:, c], h[:, c])[:len(x)] for c in (0, 1)], 1).astype(np.float32)
KW = np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585], [1, -2, 1, 1, -1.99004745483398, .99007225036621]])
def lufs(x, gated=True, floor=-70):
    """BS.1770 integrated loudness"""
    y = ss.sosfilt(KW, x, axis=0); b = int(.1*SR); n = len(y)//b
    if n < 4: return -99.
    p = (y[:n*b].reshape(n, b, -1)**2).mean(1).sum(1) if y.ndim > 1 else 2*(y[:n*b].reshape(n, b)**2).mean(1); c = np.cumsum(np.concatenate([[0], p])); p = (c[4:]-c[:-4])/4; l = -.691+10*np.log10(p+1e-12); a = p[l > floor]
    if not len(a): return -99.
    if gated: r = -.691+10*np.log10(a.mean())-10; a = p[(l > floor) & (l > r)]
    return float(-.691+10*np.log10(a.mean()))
def limit(x, ceil=-3.2, look=.004, rel=.12):
    """gain curve only, so stems can share it"""
    up = np.zeros(len(x), np.float32); n = SR*20
    for i in range(0, len(x), n):
        a = max(0, i-200); s = x[a:i+n+200]; u = np.abs(ss.resample_poly(s, 4, 1, axis=0)).max(1); u = u[:len(s)*4].reshape(-1, 4).max(1); up[i:i+n] = u[i-a:i-a+min(n, len(x)-i)]
    c = 10**(ceil/20); g = np.minimum(1, c/np.maximum(up, 1e-9)); w = int(look*SR); from scipy.ndimage import minimum_filter1d, uniform_filter1d
    g = minimum_filter1d(g, 2*w+1); g = _rel(g.astype(np.float64), np.exp(-1/(rel*SR))); return np.minimum(uniform_filter1d(g, w), 1)
@njit(cache=True)
def _rel(g, k):
    e = 1.
    for i in range(len(g)):
        e = g[i] if g[i] < e else 1-(1-e)*k if 1-(1-e)*k < g[i] else g[i]; g[i] = e
    return g
